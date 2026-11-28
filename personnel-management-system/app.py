
import os

from functools import wraps
from flask import Flask, render_template, request, redirect, session, flash, abort
from pathlib import Path
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

# Load environment variables from .env
load_dotenv(Path(__file__).resolve().parent.parent / "personnel-management-system-post" / ".env")
print("DB_PASSWORD loaded:", bool(os.getenv("DB_PASSWORD")))

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

# PostgreSQL connection settings
database_url = URL.create(
    drivername="postgresql+psycopg2",
    username="personnel_user",
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=int(os.getenv("PG_PORT", "5434")),
    database="personnel_db"
)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database
db = SQLAlchemy(app)


# Authentication: User must be logged in
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


# Authorization: User must have ADMIN role
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")

        if session.get("role") != "ADMIN":
            abort(403)

        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
@login_required
def home():
    total_employees = db.session.execute(
        text("SELECT COUNT(*) FROM employees")
    ).scalar()

    total_departments = db.session.execute(
        text("SELECT COUNT(*) FROM departments")
    ).scalar()

    pending_leave_requests = db.session.execute(
        text("SELECT COUNT(*) FROM leave_requests WHERE status = 'PENDING'")
    ).scalar()

    return render_template(
        "dashboard.html",
        total_employees=total_employees,
        total_departments=total_departments,
        pending_leave_requests=pending_leave_requests
    )


@app.route("/employees")
@login_required
def employees():
    employee_list = db.session.execute(
        text("""
            SELECT
                e.employee_id,
                e.first_name,
                e.last_name,
                e.email,
                e.phone_number,
                e.hire_date,
                e.current_salary,
                d.department_name,
                jp.position_name
            FROM employees e
            JOIN departments d
                ON e.department_id = d.department_id
            JOIN job_positions jp
                ON e.position_id = jp.position_id
            ORDER BY e.employee_id
        """)
    ).mappings().all()

    return render_template(
        "employees.html",
        employees=employee_list
    )


@app.route("/employees/add", methods=["GET", "POST"])
@admin_required
def add_employee():

    # GET: Open the form and load dropdown options
    if request.method == "GET":

        departments = db.session.execute(
            text("""
                SELECT department_id, department_name
                FROM departments
                ORDER BY department_name
            """)
        ).mappings().all()

        positions = db.session.execute(
            text("""
                SELECT position_id, position_name
                FROM job_positions
                ORDER BY position_name
            """)
        ).mappings().all()

        return render_template(
            "add_employee.html",
            departments=departments,
            positions=positions
        )

    # POST: Receive form data
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip()
    phone_number = request.form.get("phone_number", "").strip() or None
    hire_date = request.form.get("hire_date")
    current_salary = request.form.get("current_salary")
    department_id = request.form.get("department_id")
    position_id = request.form.get("position_id")

    try:
        # Check whether email already exists
        existing_email = db.session.execute(
            text("""
                SELECT employee_id
                FROM employees
                WHERE email = :email
            """),
            {"email": email}
        ).first()

        if existing_email:
            return "This email address is already registered."

        # Insert new employee
        db.session.execute(
            text("""
                INSERT INTO employees (
                    first_name,
                    last_name,
                    email,
                    phone_number,
                    hire_date,
                    current_salary,
                    department_id,
                    position_id
                )
                VALUES (
                    :first_name,
                    :last_name,
                    :email,
                    :phone_number,
                    :hire_date,
                    :current_salary,
                    :department_id,
                    :position_id
                )
            """),
            {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone_number": phone_number,
                "hire_date": hire_date,
                "current_salary": current_salary,
                "department_id": department_id,
                "position_id": position_id
            }
        )

        db.session.commit()

        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee insertion failed")
        return "Employee could not be added. Please check the entered information."


@app.route("/employees/edit/<int:employee_id>", methods=["GET", "POST"])
@admin_required
def edit_employee(employee_id):

    # GET: Load employee information
    if request.method == "GET":

        employee = db.session.execute(
            text("""
                SELECT *
                FROM employees
                WHERE employee_id = :employee_id
            """),
            {"employee_id": employee_id}
        ).mappings().first()

        if employee is None:
            return "Employee not found.", 404

        departments = db.session.execute(
            text("""
                SELECT department_id, department_name
                FROM departments
                ORDER BY department_name
            """)
        ).mappings().all()

        positions = db.session.execute(
            text("""
                SELECT position_id, position_name
                FROM job_positions
                ORDER BY position_name
            """)
        ).mappings().all()

        return render_template(
            "edit_employee.html",
            employee=employee,
            departments=departments,
            positions=positions
        )

    # POST: Receive updated information
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip()
    phone_number = request.form.get("phone_number", "").strip() or None
    hire_date = request.form.get("hire_date")
    current_salary = request.form.get("current_salary")
    department_id = request.form.get("department_id")
    position_id = request.form.get("position_id")

    try:
        # Check duplicate email (excluding current employee)
        existing_email = db.session.execute(
            text("""
                SELECT employee_id
                FROM employees
                WHERE email = :email
                AND employee_id != :employee_id
            """),
            {
                "email": email,
                "employee_id": employee_id
            }
        ).first()

        if existing_email:
            return "This email address is already registered."

        # Update employee
        db.session.execute(
            text("""
                UPDATE employees
                SET
                    first_name = :first_name,
                    last_name = :last_name,
                    email = :email,
                    phone_number = :phone_number,
                    hire_date = :hire_date,
                    current_salary = :current_salary,
                    department_id = :department_id,
                    position_id = :position_id
                WHERE employee_id = :employee_id
            """),
            {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone_number": phone_number,
                "hire_date": hire_date,
                "current_salary": current_salary,
                "department_id": department_id,
                "position_id": position_id,
                "employee_id": employee_id
            }
        )

        db.session.commit()

        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee update failed")
        return "Employee could not be updated."


@app.route("/employees/delete/<int:employee_id>", methods=["POST"])
@admin_required
def delete_employee(employee_id):

    try:
        result = db.session.execute(
            text("""
                DELETE FROM employees
                WHERE employee_id = :employee_id
            """),
            {"employee_id": employee_id}
        )

        if result.rowcount == 0:
            db.session.rollback()
            return "Employee not found.", 404

        db.session.commit()

        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee deletion failed")
        return "Employee could not be deleted. Related records may prevent deletion."


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.session.execute(
            text("""
                SELECT
                    ua.user_id,
                    ua.employee_id,
                    ua.username,
                    ua.role,
                    e.first_name,
                    e.last_name
                FROM user_accounts ua
                JOIN employees e
                    ON ua.employee_id = e.employee_id
                WHERE ua.username = :username
                  AND ua.password_hash = crypt(:password, ua.password_hash)
            """),
            {
                "username": username,
                "password": password
            }
        ).mappings().first()

        if user:
            session.clear()

            session["user_id"] = user["user_id"]
            session["employee_id"] = user["employee_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["name"] = user["first_name"] + " " + user["last_name"]

            return redirect("/")

        flash("Invalid username or password.", "error")

    return render_template("login.html")


# Logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/login")



# Test PostgreSQL connection
@app.route("/db-test")
def db_test():
    try:
        db.session.execute(text("SELECT 1"))
        return "PostgreSQL connection successful!"
    except SQLAlchemyError:
        app.logger.exception("Database connection failed")
        return "Database connection failed. Check the VS Code terminal."


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
