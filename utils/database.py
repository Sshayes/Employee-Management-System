"""
Small database helper layer built on mysql-connector-python.

Every route gets ONE connection per request (stored in Flask's `g` object)
which is closed automatically when the request ends.

All helpers take a SQL string with %s placeholders and a tuple of
parameters. The driver escapes the parameters for us, which is what
protects the app from SQL injection. NEVER build SQL with f-strings or
string concatenation using user input.
"""
import mysql.connector
from mysql.connector import Error as DatabaseError  # re-exported for app.py
from flask import current_app, g

__all__ = [
    "DatabaseError",
    "get_db",
    "close_db",
    "query_all",
    "query_one",
    "execute",
]


def get_db():
    """Return the MySQL connection for the current request (create if needed)."""
    if "db" not in g:
        cfg = current_app.config
        g.db = mysql.connector.connect(
            host=cfg["MYSQL_HOST"],
            port=cfg["MYSQL_PORT"],
            user=cfg["MYSQL_USER"],
            password=cfg["MYSQL_PASSWORD"],
            database=cfg["MYSQL_DATABASE"],
            autocommit=False,
        )
    return g.db


def close_db(exception=None):
    """Close the connection at the end of the request (registered in app.py)."""
    db = g.pop("db", None)
    if db is not None and db.is_connected():
        db.close()


def query_all(sql, params=()):
    """Run a SELECT and return a list of dicts."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def query_one(sql, params=()):
    """Run a SELECT and return a single dict (or None)."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()


def execute(sql, params=()):
    """
    Run an INSERT / UPDATE / DELETE and commit.
    Returns the new row id for INSERTs (lastrowid) or the affected row count.
    Rolls back and re-raises on error so the caller can show a message.
    """
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(sql, params)
        db.commit()
        return cursor.lastrowid or cursor.rowcount
    except DatabaseError:
        db.rollback()
        raise
    finally:
        cursor.close()
