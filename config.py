"""
Application configuration.

All secrets (database password, secret key) are read from environment
variables, which are loaded from a local `.env` file by python-dotenv.
Never commit your real `.env` file - copy `.env.example` instead.
"""
import os

from dotenv import load_dotenv

# Load variables from the .env file (if it exists) into os.environ
load_dotenv()


class Config:
    # Used by Flask to sign the session cookie and by Flask-WTF for CSRF tokens
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    # MySQL connection settings
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "employee_management")

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set SESSION_COOKIE_SECURE=true in .env when serving over HTTPS
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # CSRF tokens expire after 1 hour
    WTF_CSRF_TIME_LIMIT = 3600

    # Number of employees shown per page in the employee table
    EMPLOYEES_PER_PAGE = 10
