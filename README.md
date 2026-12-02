# EmpManager — Employee Management System

A full-stack web application for managing employees and departments, built with **Python, Flask and MySQL**, with a responsive **Bootstrap 5** admin dashboard.

An administrator can log in, register employees, update and delete their records, search and filter them, manage departments, and see live statistics on a dashboard. Every record is stored in MySQL.

> Built as a portfolio project for entry-level roles such as **Python Developer Trainee**, **Junior Web Developer** and **SQL Support**.

---

## Table of contents

1. [Features](#features)
2. [Technology stack](#technology-stack)
3. [Project structure](#project-structure)
4. [Database design](#database-design)
5. [Setup and installation](#setup-and-installation)
6. [Running the application](#running-the-application)
7. [How to use](#how-to-use)
8. [Security measures](#security-measures)
9. [Routes reference](#routes-reference)
10. [Troubleshooting](#troubleshooting)
11. [Future enhancements](#future-enhancements)
12. [What this project demonstrates](#what-this-project-demonstrates)

---

## Features

### Admin authentication
- Admin login with a username **or** email
- Passwords stored as salted hashes (Werkzeug), never as plain text
- Logout (POST + CSRF-protected)
- Every dashboard, employee and department page requires login
- Admin accounts are created from the command line (`flask create-admin`), so no password is hard-coded

### Dashboard
- Summary cards with icons: total employees, total departments, average salary, joined this month
- Bar chart of employees per department and a gender doughnut chart (Chart.js)
- Department statistics with progress bars and average salary
- Five most recently added employees
- All numbers come from live SQL queries, so they change as soon as the data changes

### Employee management
- Registration form: auto-generated Employee ID (shown as `EMP0001`), full name, email, phone, gender, date of birth, department, designation, salary, joining date, address
- Server-side validation of every field, plus duplicate-email prevention (in the app and through a `UNIQUE` constraint)
- View all employees in a responsive, paginated table
- Employee profile page
- Edit employee details
- Delete with a confirmation dialog

### Search and filtering
- Search by **Employee ID** (`7`, `0007` or `EMP0007`), **name**, **email**, or all fields together
- Filter by department
- Sort by newest, oldest, name, salary or joining date
- Filters are kept in the URL, so result pages can be bookmarked and shared

### Department management
- Create, view, update and delete departments
- A department can only be deleted when it has **no employees**: the app checks first, and the `ON DELETE RESTRICT` foreign key enforces it in MySQL
- Department page lists all of its employees

### UI / UX
- Dark-blue sidebar, top navigation bar with quick search, white cards on a light-gray background
- Responsive on desktop, tablet and mobile (the sidebar becomes a slide-out menu)
- Flash messages for every success and error
- Client-side validation hints, with the same checks repeated on the server

---

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Chart.js, vanilla JavaScript |
| Backend | Python 3.10+ |
| Framework | Flask 3, Jinja2 templates |
| Database | MySQL 8 (MariaDB 10.5+ also works) |
| DB driver | mysql-connector-python |
| Security | Werkzeug password hashing, Flask-WTF CSRF protection, Flask sessions |
| Config | python-dotenv (`.env` file) |

---

## Project structure

```
Employee management/
├── app.py                  # Flask app: routes, validation, error handlers, CLI commands
├── config.py               # Settings read from environment variables
├── requirements.txt        # Python dependencies
├── database.sql            # Creates the database, tables and sample data
├── README.md
├── .env.example            # Template for your local .env file
├── .gitignore
│
├── templates/
│   ├── base.html           # Layout: sidebar, top bar, flash messages, delete modal
│   ├── _flash.html         # Flash message partial
│   ├── login.html
│   ├── dashboard.html
│   ├── employees.html      # Table + search + filters + pagination
│   ├── _employee_form.html # Form shared by add/edit employee
│   ├── add_employee.html
│   ├── edit_employee.html
│   ├── employee_detail.html
│   ├── departments.html
│   ├── _department_form.html
│   ├── add_department.html
│   ├── edit_department.html
│   ├── department_detail.html
│   └── error.html          # 404 / 500 / database-unavailable page
│
├── static/
│   ├── css/style.css       # Theme and custom styles
│   ├── js/script.js        # Sidebar, delete modal, validation, charts
│   └── images/logo.svg
│
└── utils/
    ├── __init__.py
    └── database.py         # MySQL connection + query helpers
```

`app.py` is a single file split into numbered sections (setup → helpers → auth → dashboard → employees → departments → errors → CLI), so the whole request flow can be read top to bottom. Files beginning with `_` are partial templates that other templates include.

---

## Database design

Database: **`employee_management`**

```
┌──────────────┐         ┌──────────────────┐        ┌────────────────────┐
│    admin     │         │   departments    │ 1    * │     employees      │
├──────────────┤         ├──────────────────┤────────├────────────────────┤
│ id (PK)      │         │ department_id(PK)│        │ employee_id (PK,AI)│
│ username  UQ │         │ dept_name (UQ)   │        │ full_name          │
│ email     UQ │         │ description      │        │ email (UQ)         │
│ password_hash│         │ created_at       │        │ phone              │
│ created_at   │         └──────────────────┘        │ gender (ENUM)      │
└──────────────┘                                     │ date_of_birth      │
                                                     │ department_id (FK) │
                                                     │ designation        │
                                                     │ salary DECIMAL     │
                                                     │ joining_date       │
                                                     │ address            │
                                                     │ created_at         │
                                                     │ updated_at         │
                                                     └────────────────────┘
```

Design decisions:
- `salary` is `DECIMAL(10,2)`, because floating-point types can round money incorrectly.
- `gender` is an `ENUM('Male','Female','Other')`, so only valid values can be stored.
- `employees.email` is `UNIQUE`, so duplicates are blocked even if the app check is bypassed.
- `employees.department_id` → `departments.department_id` uses `ON DELETE RESTRICT`, so a department that still has employees cannot be deleted.
- `updated_at` updates automatically through `ON UPDATE CURRENT_TIMESTAMP`.
- Indexes on `full_name` and `department_id` speed up search and filtering.

`database.sql` also inserts **5 departments** (Human Resources, Information Technology, Finance, Marketing, Sales) and **12 sample employees**.

---

## Setup and installation

### Prerequisites
- **Python 3.10 or newer**: `python --version`
- **MySQL Server 8** (or MariaDB): download the *MySQL Installer for Windows* from mysql.com, or use XAMPP/WAMP
- Git (optional)

### 1. Get the code
```bash
git clone <your-repo-url> employee-management
cd employee-management
```
(or download and unzip the folder, then `cd` into it)

### 2. Create and activate a virtual environment
**Windows (PowerShell)**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```
If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
If `python` points to another interpreter (e.g. MSYS2), create the venv with the Python launcher instead: `py -3.11 -m venv venv`.

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create the MySQL database
Make sure the MySQL server is running, then from the project folder:
```bash
mysql -u root -p < database.sql
```
Or open **MySQL Workbench** → *File → Open SQL Script* → `database.sql` → run it (⚡).

> ⚠️ `database.sql` **drops** any existing `employee_management` database first. Run it only for a fresh setup.

*(Optional, recommended)* Create a dedicated MySQL user instead of using `root`:
```sql
CREATE USER 'emp_app'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON employee_management.* TO 'emp_app'@'localhost';
FLUSH PRIVILEGES;
```

### 5. Configure environment variables
Copy the example file and edit it:
```powershell
copy .env.example .env      # Windows
```
```bash
cp .env.example .env        # macOS / Linux
```
Then set at least:
```ini
SECRET_KEY=<paste output of: python -c "import secrets; print(secrets.token_hex(32))">
MYSQL_USER=root
MYSQL_PASSWORD=<your MySQL password>
```

### 6. Check the database connection
```bash
flask --app app check-db
```
Expected output:
```
admin        0 row(s)
departments  5 row(s)
employees    12 row(s)
Database connection OK.
```

### 7. Create your admin account
```bash
flask --app app create-admin
```
You will be asked for a username, email and password (minimum 8 characters, typed twice and hidden). Run the same command again with an existing username to reset that admin's password.

---

## Running the application

```bash
flask --app app run
```
or
```bash
python app.py
```
Open **http://127.0.0.1:5000** and log in with the admin account you created.

With `FLASK_DEBUG=1` in `.env`, the server reloads automatically when you change code. Set it to `0` for anything other than local development.

---

## How to use

1. **Log in** with your admin username (or email) and password.
2. **Dashboard** shows the totals, charts, department breakdown and newest employees.
3. **Employees → Add Employee**: fill in the form. Errors appear under each field, and the ID is assigned when you save.
4. **Employees → All Employees**: search, choose *Search in* (ID / Name / Email), pick a department or sort order, and page through the results. Use 👁 to view, ✏️ to edit and 🗑 to delete (a confirmation dialog appears first).
5. **Departments**: add, edit or open a department to see its employees. The delete button is disabled while a department has employees.
6. **Logout** from the sidebar or the user menu in the top-right corner.

---

## Security measures

| Threat | Protection |
|---|---|
| SQL injection | Every query uses `%s` placeholders. User input is never concatenated into SQL, and sort columns come from a fixed whitelist. |
| Password leaks | `generate_password_hash` / `check_password_hash` from Werkzeug (salted scrypt/pbkdf2) |
| CSRF | `Flask-WTF` `CSRFProtect`: every POST form carries a `csrf_token` |
| Unauthorized access | `@login_required` decorator on all protected routes |
| Session fixation | Session cleared on login; cookies are `HttpOnly` and `SameSite=Lax` |
| Open redirect | The `?next=` URL after login must be a local path |
| XSS | Jinja2 auto-escapes all output |
| Hard-coded secrets | Credentials live in `.env` (git-ignored); no default admin password |
| User enumeration | Login shows the same error for a wrong username or a wrong password |
| Bad data | Server-side validation + DB constraints (`UNIQUE`, `ENUM`, `CHECK`, FK) |

---

## Routes reference

| Method | URL | Description |
|---|---|---|
| GET/POST | `/login` | Admin login |
| POST | `/logout` | Logout |
| GET | `/dashboard` | Statistics dashboard |
| GET | `/employees` | List, with `q`, `search_by`, `department_id`, `sort`, `page` |
| GET/POST | `/employees/add` | Register an employee |
| GET | `/employees/<id>` | Employee profile |
| GET/POST | `/employees/<id>/edit` | Update an employee |
| POST | `/employees/<id>/delete` | Delete an employee |
| GET | `/departments` | List departments |
| GET/POST | `/departments/add` | Create a department |
| GET | `/departments/<id>` | Department and its employees |
| GET/POST | `/departments/<id>/edit` | Update a department |
| POST | `/departments/<id>/delete` | Delete (only if empty) |

CLI commands: `flask --app app create-admin`, `flask --app app check-db`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| *"Database unavailable"* page / `Can't connect to MySQL server` | Start the MySQL service (Windows: *Services → MySQL80 → Start*), then check `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER` and `MYSQL_PASSWORD` in `.env`. |
| `Access denied for user` | Wrong MySQL username or password in `.env`. |
| `Unknown database 'employee_management'` | Run `database.sql` (step 4). |
| `Table 'admin' doesn't exist` | Same: run `database.sql`. |
| Login always fails | Create an admin with `flask --app app create-admin`. |
| *"Your form session expired"* | The CSRF token expired after an hour. Reload the page and submit again. |
| `'flask' is not recognized` | Activate the virtual environment first. |
| Charts not showing | Chart.js loads from a CDN, so you need an internet connection. The rest of the page still works without it. |

---

## Future enhancements

- Role-based access (Super Admin / HR / Viewer)
- Employee profile photos and document uploads
- Export the employee list to CSV / Excel / PDF
- Attendance and leave management
- Payroll and salary history
- Password reset by email
- REST API (Flask blueprints + JSON) for a mobile app
- Unit tests with `pytest` and a test database
- Docker Compose setup (Flask + MySQL)
- Deployment to Render / Railway / PythonAnywhere

---

## What this project demonstrates

- Building a CRUD web application with **Flask** routes, templates and sessions
- Relational database design: primary keys, foreign keys, unique constraints, ENUMs, indexes
- Writing **SQL**: `JOIN`, `LEFT JOIN`, `GROUP BY`, aggregates (`COUNT`, `AVG`, `SUM`), `LIKE` search, pagination with `LIMIT/OFFSET`
- Secure coding: parameterized queries, password hashing, CSRF protection, environment-based configuration
- Server-side and client-side form validation
- A responsive UI with Bootstrap 5 and custom CSS
- Handling errors gracefully with flash messages and custom error pages

**Resume line:**
> *Developed a full-stack Employee Management System using Python (Flask), MySQL and Bootstrap 5, with secure admin authentication, CRUD operations, search/filtering, department management and a live analytics dashboard; used parameterized SQL queries, password hashing and CSRF protection.*

---

## License
MIT. Free to use for learning and portfolio purposes.
