"""
Employee Management System
==========================
A Flask + MySQL web application that lets an administrator manage
employees and departments.

File layout (read top to bottom):
    1. App setup
    2. Helpers (login_required, template filters, validation)
    3. Authentication routes   (/login, /logout)
    4. Dashboard route         (/dashboard)
    5. Employee routes         (/employees ...)
    6. Department routes       (/departments ...)
    7. Error handlers
    8. CLI command to create an admin securely
"""
import logging
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
from math import ceil

import click
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from mysql.connector import errorcode
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from utils.database import (
    DatabaseError,
    close_db,
    execute,
    get_db,
    query_all,
    query_one,
)

# ---------------------------------------------------------------------------
# 1. App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)

csrf = CSRFProtect(app)          # adds CSRF checks to every POST request
app.teardown_appcontext(close_db)  # close the DB connection after each request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

if app.config["SECRET_KEY"] == "dev-only-change-me":
    log.warning("SECRET_KEY is not set. Set it in your .env file before deploying.")

GENDERS = ("Male", "Female", "Other")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")


# ---------------------------------------------------------------------------
# 2. Helpers
# ---------------------------------------------------------------------------
def login_required(view):
    """Decorator: redirect to the login page if no admin is logged in."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def is_safe_next_url(target):
    """Only allow redirects to paths on this site (prevents open redirects)."""
    return bool(target) and target.startswith("/") and not target.startswith("//")


@app.template_filter("emp_code")
def emp_code(employee_id):
    """Turn the numeric id 7 into a readable employee code 'EMP0007'."""
    return f"EMP{int(employee_id):04d}"


@app.template_filter("currency")
def currency(value):
    """Format a number as money, e.g. 95000 -> '₹95,000.00'."""
    return f"₹{float(value or 0):,.2f}"


@app.template_filter("datefmt")
def datefmt(value, fmt="%d %b %Y"):
    """Format a date/datetime for display, e.g. '01 Jun 2021'."""
    return value.strftime(fmt) if value else "-"


@app.context_processor
def inject_globals():
    """Values available in every template."""
    return {
        "current_admin": session.get("admin_username"),
        "current_year": date.today().year,
    }


def parse_employee_code(text):
    """Accept '7', '0007' or 'EMP0007' and return the integer 7 (or None)."""
    cleaned = text.strip().upper()
    if cleaned.startswith("EMP"):
        cleaned = cleaned[3:]
    return int(cleaned) if cleaned.isdigit() else None


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def get_departments():
    return query_all(
        "SELECT department_id, department_name FROM departments ORDER BY department_name"
    )


def validate_employee(form, employee_id=None):
    """
    Server-side validation for the add/edit employee forms.

    Returns (data, errors):
        data   - cleaned values ready to save
        errors - dict of field name -> error message (empty if valid)
    """
    errors = {}
    data = {
        "full_name": form.get("full_name", "").strip(),
        "email": form.get("email", "").strip().lower(),
        "phone": form.get("phone", "").strip().replace(" ", "").replace("-", ""),
        "gender": form.get("gender", "").strip(),
        "date_of_birth": form.get("date_of_birth", "").strip(),
        "department_id": form.get("department_id", "").strip(),
        "designation": form.get("designation", "").strip(),
        "salary": form.get("salary", "").strip(),
        "joining_date": form.get("joining_date", "").strip(),
        "address": form.get("address", "").strip(),
    }

    # Required fields
    labels = {
        "full_name": "Full name",
        "email": "Email",
        "phone": "Phone number",
        "gender": "Gender",
        "date_of_birth": "Date of birth",
        "department_id": "Department",
        "designation": "Designation",
        "salary": "Salary",
        "joining_date": "Joining date",
        "address": "Address",
    }
    for field, label in labels.items():
        if not data[field]:
            errors[field] = f"{label} is required."

    # Full name
    if "full_name" not in errors:
        if not 3 <= len(data["full_name"]) <= 100:
            errors["full_name"] = "Full name must be 3-100 characters."
        elif not re.fullmatch(r"[A-Za-z .'-]+", data["full_name"]):
            errors["full_name"] = "Full name may contain only letters, spaces, . ' and -"

    # Email format + uniqueness
    if "email" not in errors:
        if len(data["email"]) > 120 or not EMAIL_RE.match(data["email"]):
            errors["email"] = "Enter a valid email address."
        else:
            existing = query_one(
                "SELECT employee_id FROM employees WHERE email = %s AND employee_id <> %s",
                (data["email"], employee_id or 0),
            )
            if existing:
                errors["email"] = "Another employee already uses this email address."

    # Phone
    if "phone" not in errors and not PHONE_RE.match(data["phone"]):
        errors["phone"] = "Phone must be 10-15 digits (optionally starting with +)."

    # Gender
    if "gender" not in errors and data["gender"] not in GENDERS:
        errors["gender"] = "Select a valid gender."

    # Department must exist
    if "department_id" not in errors:
        if not data["department_id"].isdigit() or not query_one(
            "SELECT department_id FROM departments WHERE department_id = %s",
            (int(data["department_id"]),),
        ):
            errors["department_id"] = "Select a valid department."

    # Designation
    if "designation" not in errors and len(data["designation"]) > 100:
        errors["designation"] = "Designation must be at most 100 characters."

    # Salary
    if "salary" not in errors:
        try:
            salary = Decimal(data["salary"])
            if salary < 0 or salary > Decimal("99999999.99"):
                raise InvalidOperation
            data["salary"] = salary.quantize(Decimal("0.01"))
        except InvalidOperation:
            errors["salary"] = "Enter a valid salary between 0 and 99,999,999.99."

    # Dates
    today = date.today()
    dob = parse_date(data["date_of_birth"])
    doj = parse_date(data["joining_date"])
    if "date_of_birth" not in errors:
        if not dob:
            errors["date_of_birth"] = "Enter a valid date."
        elif (today - dob).days < 18 * 365.25:
            errors["date_of_birth"] = "Employee must be at least 18 years old."
        elif dob.year < 1900:
            errors["date_of_birth"] = "Enter a realistic date of birth."
    if "joining_date" not in errors:
        if not doj:
            errors["joining_date"] = "Enter a valid date."
        elif doj > today:
            errors["joining_date"] = "Joining date cannot be in the future."
        elif dob and doj <= dob:
            errors["joining_date"] = "Joining date must be after the date of birth."

    # Address
    if "address" not in errors and len(data["address"]) > 255:
        errors["address"] = "Address must be at most 255 characters."

    return data, errors


def validate_department(form, department_id=None):
    errors = {}
    data = {
        "department_name": form.get("department_name", "").strip(),
        "description": form.get("description", "").strip(),
    }
    if not data["department_name"]:
        errors["department_name"] = "Department name is required."
    elif not 2 <= len(data["department_name"]) <= 100:
        errors["department_name"] = "Department name must be 2-100 characters."
    elif query_one(
        "SELECT department_id FROM departments "
        "WHERE department_name = %s AND department_id <> %s",
        (data["department_name"], department_id or 0),
    ):
        errors["department_name"] = "A department with this name already exists."
    if len(data["description"]) > 255:
        errors["description"] = "Description must be at most 255 characters."
    return data, errors


# ---------------------------------------------------------------------------
# 3. Authentication
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return redirect(url_for("dashboard" if "admin_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Username and password are required.", "danger")
            return render_template("login.html", username=identifier), 400

        admin = query_one(
            "SELECT id, username, password_hash FROM admin "
            "WHERE username = %s OR email = %s",
            (identifier, identifier.lower()),
        )
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()  # start a fresh session (prevents session fixation)
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash(f"Welcome back, {admin['username']}!", "success")
            next_url = request.args.get("next")
            return redirect(next_url if is_safe_next_url(next_url) else url_for("dashboard"))

        # Same message for wrong user OR wrong password (don't reveal which)
        flash("Invalid username or password.", "danger")
        return render_template("login.html", username=identifier), 401

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# 4. Dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    totals = query_one(
        """
        SELECT
            (SELECT COUNT(*) FROM employees)                    AS total_employees,
            (SELECT COUNT(*) FROM departments)                  AS total_departments,
            (SELECT COALESCE(AVG(salary), 0) FROM employees)    AS average_salary,
            (SELECT COUNT(*) FROM employees
              WHERE joining_date >= CURDATE() - INTERVAL (DAYOFMONTH(CURDATE()) - 1) DAY
            ) AS joined_this_month
        """
    )
    department_stats = query_all(
        """
        SELECT d.department_id,
               d.department_name,
               COUNT(e.employee_id)          AS employee_count,
               COALESCE(AVG(e.salary), 0)    AS average_salary
        FROM departments d
        LEFT JOIN employees e ON e.department_id = d.department_id
        GROUP BY d.department_id, d.department_name
        ORDER BY employee_count DESC, d.department_name
        """
    )
    gender_stats = query_all(
        "SELECT gender, COUNT(*) AS total FROM employees GROUP BY gender ORDER BY gender"
    )
    recent_employees = query_all(
        """
        SELECT e.employee_id, e.full_name, e.email, e.designation, e.joining_date,
               d.department_name
        FROM employees e
        JOIN departments d ON d.department_id = e.department_id
        ORDER BY e.created_at DESC, e.employee_id DESC
        LIMIT 5
        """
    )
    return render_template(
        "dashboard.html",
        totals=totals,
        department_stats=department_stats,
        gender_stats=gender_stats,
        recent_employees=recent_employees,
    )


# ---------------------------------------------------------------------------
# 5. Employees
# ---------------------------------------------------------------------------
# Whitelist of sort options -> SQL. User input is never put into SQL directly.
EMPLOYEE_SORTS = {
    "newest": "e.employee_id DESC",
    "oldest": "e.employee_id ASC",
    "name": "e.full_name ASC",
    "salary_high": "e.salary DESC",
    "salary_low": "e.salary ASC",
    "joining": "e.joining_date DESC",
}


@app.route("/employees")
@login_required
def employees():
    q = request.args.get("q", "").strip()
    search_by = request.args.get("search_by", "all")
    department_id = request.args.get("department_id", "").strip()
    sort = request.args.get("sort", "newest")
    if sort not in EMPLOYEE_SORTS:
        sort = "newest"
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = app.config["EMPLOYEES_PER_PAGE"]

    # Build the WHERE clause from fixed SQL fragments + %s parameters
    conditions, params = [], []
    if q:
        like = f"%{q}%"
        emp_id = parse_employee_code(q)
        if search_by == "id":
            conditions.append("e.employee_id = %s")
            params.append(emp_id if emp_id is not None else -1)
        elif search_by == "name":
            conditions.append("e.full_name LIKE %s")
            params.append(like)
        elif search_by == "email":
            conditions.append("e.email LIKE %s")
            params.append(like)
        else:  # search everything
            conditions.append(
                "(e.full_name LIKE %s OR e.email LIKE %s OR e.designation LIKE %s"
                " OR e.employee_id = %s)"
            )
            params.extend([like, like, like, emp_id if emp_id is not None else -1])
    if department_id.isdigit():
        conditions.append("e.department_id = %s")
        params.append(int(department_id))

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    total = query_one(f"SELECT COUNT(*) AS n FROM employees e {where_sql}", tuple(params))["n"]
    total_pages = max(ceil(total / per_page), 1)
    page = min(page, total_pages)

    rows = query_all(
        f"""
        SELECT e.employee_id, e.full_name, e.email, e.phone, e.gender,
               e.designation, e.salary, e.joining_date, d.department_name
        FROM employees e
        JOIN departments d ON d.department_id = e.department_id
        {where_sql}
        ORDER BY {EMPLOYEE_SORTS[sort]}
        LIMIT %s OFFSET %s
        """,
        tuple(params) + (per_page, (page - 1) * per_page),
    )

    return render_template(
        "employees.html",
        employees=rows,
        departments=get_departments(),
        total=total,
        page=page,
        total_pages=total_pages,
        filters={
            "q": q,
            "search_by": search_by,
            "department_id": department_id,
            "sort": sort,
        },
    )


@app.route("/employees/add", methods=["GET", "POST"])
@login_required
def add_employee():
    departments = get_departments()
    if not departments:
        flash("Create at least one department before adding employees.", "warning")
        return redirect(url_for("add_department"))

    if request.method == "POST":
        data, errors = validate_employee(request.form)
        if not errors:
            try:
                new_id = execute(
                    """
                    INSERT INTO employees
                        (full_name, email, phone, gender, date_of_birth, department_id,
                         designation, salary, joining_date, address)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        data["full_name"], data["email"], data["phone"], data["gender"],
                        data["date_of_birth"], int(data["department_id"]),
                        data["designation"], data["salary"], data["joining_date"],
                        data["address"],
                    ),
                )
                flash(f"Employee {emp_code(new_id)} - {data['full_name']} added successfully.", "success")
                return redirect(url_for("employees"))
            except DatabaseError as err:
                if err.errno == errorcode.ER_DUP_ENTRY:
                    errors["email"] = "Another employee already uses this email address."
                else:
                    log.exception("Failed to add employee")
                    flash("Could not save the employee. Please try again.", "danger")
        flash("Please fix the highlighted errors.", "danger")
        return render_template(
            "add_employee.html", form=request.form, errors=errors,
            departments=departments, genders=GENDERS,
        ), 400

    return render_template(
        "add_employee.html", form={}, errors={}, departments=departments, genders=GENDERS
    )


def get_employee_or_404(employee_id):
    employee = query_one(
        """
        SELECT e.*, d.department_name
        FROM employees e
        JOIN departments d ON d.department_id = e.department_id
        WHERE e.employee_id = %s
        """,
        (employee_id,),
    )
    if employee is None:
        abort(404)
    return employee


@app.route("/employees/<int:employee_id>")
@login_required
def view_employee(employee_id):
    return render_template("employee_detail.html", employee=get_employee_or_404(employee_id))


@app.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@login_required
def edit_employee(employee_id):
    employee = get_employee_or_404(employee_id)
    departments = get_departments()

    if request.method == "POST":
        data, errors = validate_employee(request.form, employee_id=employee_id)
        if not errors:
            try:
                execute(
                    """
                    UPDATE employees
                    SET full_name = %s, email = %s, phone = %s, gender = %s,
                        date_of_birth = %s, department_id = %s, designation = %s,
                        salary = %s, joining_date = %s, address = %s
                    WHERE employee_id = %s
                    """,
                    (
                        data["full_name"], data["email"], data["phone"], data["gender"],
                        data["date_of_birth"], int(data["department_id"]),
                        data["designation"], data["salary"], data["joining_date"],
                        data["address"], employee_id,
                    ),
                )
                flash(f"Employee {emp_code(employee_id)} updated successfully.", "success")
                return redirect(url_for("employees"))
            except DatabaseError as err:
                if err.errno == errorcode.ER_DUP_ENTRY:
                    errors["email"] = "Another employee already uses this email address."
                else:
                    log.exception("Failed to update employee %s", employee_id)
                    flash("Could not update the employee. Please try again.", "danger")
        flash("Please fix the highlighted errors.", "danger")
        return render_template(
            "edit_employee.html", employee=employee, form=request.form, errors=errors,
            departments=departments, genders=GENDERS,
        ), 400

    # Pre-fill the form with the stored values (dates as YYYY-MM-DD strings)
    form = {
        **employee,
        "date_of_birth": employee["date_of_birth"].isoformat(),
        "joining_date": employee["joining_date"].isoformat(),
        "department_id": str(employee["department_id"]),
    }
    return render_template(
        "edit_employee.html", employee=employee, form=form, errors={},
        departments=departments, genders=GENDERS,
    )


@app.route("/employees/<int:employee_id>/delete", methods=["POST"])
@login_required
def delete_employee(employee_id):
    employee = get_employee_or_404(employee_id)
    try:
        execute("DELETE FROM employees WHERE employee_id = %s", (employee_id,))
        flash(f"Employee {emp_code(employee_id)} - {employee['full_name']} deleted.", "success")
    except DatabaseError:
        log.exception("Failed to delete employee %s", employee_id)
        flash("Could not delete the employee. Please try again.", "danger")
    return redirect(request.referrer if is_safe_referrer() else url_for("employees"))


def is_safe_referrer():
    """Return to the list page the user came from, but only on this site."""
    ref = request.referrer or ""
    return ref.startswith(request.host_url) and "/employees" in ref and "/edit" not in ref


# ---------------------------------------------------------------------------
# 6. Departments
# ---------------------------------------------------------------------------
@app.route("/departments")
@login_required
def departments():
    rows = query_all(
        """
        SELECT d.department_id, d.department_name, d.description, d.created_at,
               COUNT(e.employee_id)       AS employee_count,
               COALESCE(SUM(e.salary), 0) AS total_salary
        FROM departments d
        LEFT JOIN employees e ON e.department_id = d.department_id
        GROUP BY d.department_id, d.department_name, d.description, d.created_at
        ORDER BY d.department_name
        """
    )
    return render_template("departments.html", departments=rows)


@app.route("/departments/<int:department_id>")
@login_required
def view_department(department_id):
    department = query_one(
        "SELECT * FROM departments WHERE department_id = %s", (department_id,)
    )
    if department is None:
        abort(404)
    members = query_all(
        """
        SELECT employee_id, full_name, email, phone, designation, salary, joining_date
        FROM employees WHERE department_id = %s ORDER BY full_name
        """,
        (department_id,),
    )
    return render_template("department_detail.html", department=department, employees=members)


@app.route("/departments/add", methods=["GET", "POST"])
@login_required
def add_department():
    if request.method == "POST":
        data, errors = validate_department(request.form)
        if not errors:
            try:
                execute(
                    "INSERT INTO departments (department_name, description) VALUES (%s, %s)",
                    (data["department_name"], data["description"] or None),
                )
                flash(f"Department '{data['department_name']}' created.", "success")
                return redirect(url_for("departments"))
            except DatabaseError as err:
                if err.errno == errorcode.ER_DUP_ENTRY:
                    errors["department_name"] = "A department with this name already exists."
                else:
                    log.exception("Failed to add department")
                    flash("Could not save the department. Please try again.", "danger")
        flash("Please fix the highlighted errors.", "danger")
        return render_template("add_department.html", form=request.form, errors=errors), 400
    return render_template("add_department.html", form={}, errors={})


@app.route("/departments/<int:department_id>/edit", methods=["GET", "POST"])
@login_required
def edit_department(department_id):
    department = query_one(
        "SELECT * FROM departments WHERE department_id = %s", (department_id,)
    )
    if department is None:
        abort(404)

    if request.method == "POST":
        data, errors = validate_department(request.form, department_id=department_id)
        if not errors:
            try:
                execute(
                    "UPDATE departments SET department_name = %s, description = %s "
                    "WHERE department_id = %s",
                    (data["department_name"], data["description"] or None, department_id),
                )
                flash(f"Department '{data['department_name']}' updated.", "success")
                return redirect(url_for("departments"))
            except DatabaseError as err:
                if err.errno == errorcode.ER_DUP_ENTRY:
                    errors["department_name"] = "A department with this name already exists."
                else:
                    log.exception("Failed to update department %s", department_id)
                    flash("Could not update the department. Please try again.", "danger")
        flash("Please fix the highlighted errors.", "danger")
        return render_template(
            "edit_department.html", department=department, form=request.form, errors=errors
        ), 400

    form = {**department, "description": department["description"] or ""}
    return render_template("edit_department.html", department=department, form=form, errors={})


@app.route("/departments/<int:department_id>/delete", methods=["POST"])
@login_required
def delete_department(department_id):
    department = query_one(
        "SELECT department_name FROM departments WHERE department_id = %s", (department_id,)
    )
    if department is None:
        abort(404)

    count = query_one(
        "SELECT COUNT(*) AS n FROM employees WHERE department_id = %s", (department_id,)
    )["n"]
    if count:
        flash(
            f"Cannot delete '{department['department_name']}': it still has {count} "
            "employee(s). Move or delete them first.",
            "warning",
        )
        return redirect(url_for("departments"))

    try:
        execute("DELETE FROM departments WHERE department_id = %s", (department_id,))
        flash(f"Department '{department['department_name']}' deleted.", "success")
    except DatabaseError as err:
        # The foreign key (ON DELETE RESTRICT) is a second safety net
        if err.errno == errorcode.ER_ROW_IS_REFERENCED_2:
            flash("Cannot delete a department that still has employees.", "warning")
        else:
            log.exception("Failed to delete department %s", department_id)
            flash("Could not delete the department. Please try again.", "danger")
    return redirect(url_for("departments"))


# ---------------------------------------------------------------------------
# 7. Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    flash("Your form session expired. Please try again.", "warning")
    return redirect(request.referrer or url_for("index"))


@app.errorhandler(404)
def not_found(error):
    return render_template(
        "error.html", code=404, title="Page not found",
        message="The page or record you are looking for does not exist.",
    ), 404


@app.errorhandler(DatabaseError)
def handle_database_error(error):
    log.error("Database error: %s", error)
    return render_template(
        "error.html", code=503, title="Database unavailable",
        message="We could not reach the database. Check that MySQL is running "
                "and that your .env settings are correct.",
    ), 503


@app.errorhandler(500)
def server_error(error):
    return render_template(
        "error.html", code=500, title="Something went wrong",
        message="An unexpected error occurred. Please try again.",
    ), 500


# ---------------------------------------------------------------------------
# 8. CLI: create an admin account securely
#    Usage:  flask --app app create-admin
# ---------------------------------------------------------------------------
@app.cli.command("create-admin")
@click.option("--username", prompt=True, help="Admin username")
@click.option("--email", prompt=True, help="Admin email")
@click.password_option(help="Admin password (asked twice, hidden)")
def create_admin(username, email, password):
    """Create (or reset the password of) an admin user."""
    username, email = username.strip(), email.strip().lower()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        raise click.BadParameter("3-50 letters, digits, _ . or -", param_hint="username")
    if not EMAIL_RE.match(email):
        raise click.BadParameter("not a valid email address", param_hint="email")
    if len(password) < 8:
        raise click.BadParameter("must be at least 8 characters", param_hint="password")

    password_hash = generate_password_hash(password)
    existing = query_one("SELECT id FROM admin WHERE username = %s", (username,))
    try:
        if existing:
            execute(
                "UPDATE admin SET email = %s, password_hash = %s WHERE id = %s",
                (email, password_hash, existing["id"]),
            )
            click.secho(f"Admin '{username}' updated.", fg="green")
        else:
            execute(
                "INSERT INTO admin (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, password_hash),
            )
            click.secho(f"Admin '{username}' created. You can now log in.", fg="green")
    except DatabaseError as err:
        raise click.ClickException(f"Database error: {err.msg}")


@app.cli.command("check-db")
def check_db():
    """Verify the database connection and print table row counts."""
    get_db()
    for table in ("admin", "departments", "employees"):
        n = query_one(f"SELECT COUNT(*) AS n FROM {table}")["n"]
        click.echo(f"{table:<12} {n} row(s)")
    click.secho("Database connection OK.", fg="green")


if __name__ == "__main__":
    # Debug mode is controlled by FLASK_DEBUG in .env (never enable it in production)
    app.run(debug=app.config["DEBUG"])
