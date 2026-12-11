
import os
import secrets
import hmac
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from functools import wraps
from flask import Flask, render_template, request, redirect, session, flash, abort, url_for
from pathlib import Path
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

# Load environment variables from .env
load_dotenv(Path(__file__).resolve().parent.parent / "personnel-management-system-post" / ".env")

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true")

@app.before_request
def protect_forms():
    if request.method == "POST":
        token = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")
        if not token or not hmac.compare_digest(token, supplied):
            abort(400)

@app.context_processor
def csrf_context():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return {"csrf_token": session["csrf_token"]}

# PostgreSQL connection settings
database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER", "personnel_user"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", os.getenv("PG_PORT", "5434"))),
    database=os.getenv("DB_NAME", "personnel_db")
)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database
db = SQLAlchemy(app)

@app.template_filter('employee_number')
def employee_number(value):
    return f'EMP-{int(value):03d}' if value is not None else '—'

@app.context_processor
def sorting_helpers():
    def sort_url(column):
        args = request.args.to_dict()
        direction = 'desc' if args.get('sort') == column and args.get('direction') != 'desc' else 'asc'
        args.update(sort=column, direction=direction)
        args.update(request.view_args or {})
        return url_for(request.endpoint, **args)
    return {'sort_url': sort_url}

def sort_records(rows, key, direction):
    present = [row for row in rows if key(row) is not None]
    missing = [row for row in rows if key(row) is None]
    def sort_value(row):
        value = key(row)
        return value.casefold() if isinstance(value, str) else value
    return sorted(present, key=sort_value, reverse=direction == 'desc') + missing


# Authentication: User must be logged in
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        account = db.session.execute(text("SELECT employee_id, role FROM user_accounts WHERE user_id = :id"), {"id": session["user_id"]}).mappings().first()
        if not account or account['employee_id'] != session.get('employee_id'):
            session.clear()
            return redirect('/login')
        session['role'] = account['role']
        return f(*args, **kwargs)
    return decorated_function


# Authorization: User must have ADMIN role
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        account = db.session.execute(text("SELECT employee_id, role FROM user_accounts WHERE user_id = :id"), {"id": session["user_id"]}).mappings().first()
        if not account or account['employee_id'] != session.get('employee_id'):
            session.clear()
            return redirect('/login')
        session['role'] = account['role']
        if account['role'] != "ADMIN":
            abort(403)

        return f(*args, **kwargs)
    return decorated_function

def employee_validation_errors():
    errors = {}
    for field in ('first_name', 'last_name'):
        if not 0 < len(request.form.get(field, '').strip()) <= 50:
            errors[field] = 'Enter a name of up to 50 characters.'
    email = request.form.get('email', '').strip()
    if len(email) > 100 or re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) is None:
        errors['email'] = 'Enter a valid email address.'
    if re.fullmatch(r'[0-9+() .-]{0,20}', request.form.get('phone_number', '').strip()) is None:
        errors['phone_number'] = 'Enter a valid phone number of up to 20 characters.'
    try:
        date.fromisoformat(request.form.get('hire_date', ''))
    except ValueError:
        errors['hire_date'] = 'Enter a valid hire date.'
    try:
        salary = Decimal(request.form.get('current_salary', ''))
        if not salary.is_finite() or not 0 <= salary < 100000000:
            raise ValueError()
    except (ValueError, InvalidOperation):
        errors['current_salary'] = 'Enter a non-negative salary below 100,000,000.'
    for field in ('department_id', 'position_id'):
        try:
            if int(request.form.get(field, '')) <= 0:
                raise ValueError()
        except ValueError:
            errors[field] = 'Select a valid option.'
    return errors

def employee_form_error(edit=False, errors=None):
    departments = db.session.execute(text('SELECT department_id, department_name FROM departments ORDER BY department_name')).mappings().all()
    positions = db.session.execute(text('SELECT position_id, position_name FROM job_positions ORDER BY position_name')).mappings().all()
    return render_template('edit_employee.html' if edit else 'add_employee.html',
                           employee=request.form, departments=departments, positions=positions, errors=errors or {}), 400


@app.route("/")
@login_required
def home():
    if session.get('role') != 'ADMIN':
        employee_id = session['employee_id']
        counts = db.session.execute(text("""
            SELECT (SELECT count(*) FROM leave_requests WHERE employee_id=:id AND status='PENDING') AS pending,
                   (SELECT count(*) FROM leave_requests WHERE employee_id=:id AND status='APPROVED') AS approved,
                   (SELECT count(*) FROM attendance WHERE employee_id=:id) AS attendance
        """), {'id': employee_id}).mappings().one()
        return render_template('user_dashboard.html', counts=counts, employee_number=employee_number(employee_id))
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
        , module_count=len(MODULES) + 1
    )


@app.route("/employees")
@admin_required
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

    query = request.args.get('q', '').strip().casefold()
    department = request.args.get('department', '').strip()
    position = request.args.get('position', '').strip()
    departments = sorted({row['department_name'] for row in employee_list})
    positions = sorted({row['position_name'] for row in employee_list})
    filtered = [row for row in employee_list if
        (not query or query in (f"{row['first_name']} {row['last_name']} {employee_number(row['employee_id'])}").casefold()) and
        (not department or row['department_name'] == department) and
        (not position or row['position_name'] == position)]
    sort_columns = {'employee_number': lambda r: r['employee_id'],
                    'employee': lambda r: f"{r['first_name']} {r['last_name']}",
                    'email': lambda r: r['email'], 'department_name': lambda r: r['department_name'],
                    'position_name': lambda r: r['position_name'], 'hire_date': lambda r: r['hire_date'],
                    'current_salary': lambda r: r['current_salary']}
    sort_by = request.args.get('sort', '')
    direction = request.args.get('direction', 'asc')
    if sort_by in sort_columns and direction in ('asc', 'desc'):
        filtered = sort_records(filtered, sort_columns[sort_by], direction)
    return render_template(
        "employees.html",
        employees=filtered, departments=departments, positions=positions,
        query=query, department=department, position=position, total_count=len(employee_list)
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
    errors = employee_validation_errors()
    if errors:
        flash('Please enter valid employee information.', 'error')
        return employee_form_error(errors=errors)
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
            flash('This email address is already registered.', 'error')
            return employee_form_error(errors={'email': 'This email address is already registered.'})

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

        flash('Employee added.', 'success')
        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee insertion failed")
        flash('Employee could not be added. Please check the entered information.', 'error')
        return employee_form_error()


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
            abort(404)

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
    errors = employee_validation_errors()
    if errors:
        flash('Please enter valid employee information.', 'error')
        return employee_form_error(edit=True, errors=errors)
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
            flash('This email address is already registered.', 'error')
            return employee_form_error(edit=True, errors={'email': 'This email address is already registered.'})

        # Update employee
        result = db.session.execute(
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

        if not result.rowcount:
            abort(404)
        db.session.commit()

        flash('Employee updated.', 'success')
        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee update failed")
        flash('Employee could not be updated. Please check the entered information.', 'error')
        return employee_form_error(edit=True)


@app.route("/employees/delete/<int:employee_id>", methods=["POST"])
@admin_required
def delete_employee(employee_id):

    try:
        if not db.session.execute(text("SELECT employee_id FROM employees WHERE employee_id = :id FOR UPDATE"), {"id": employee_id}).first():
            abort(404)
        related = db.session.execute(text("""
            SELECT EXISTS (SELECT 1 FROM attendance WHERE employee_id = :id)
                OR EXISTS (SELECT 1 FROM leave_requests WHERE employee_id = :id OR approved_by_employee_id = :id)
                OR EXISTS (SELECT 1 FROM payroll WHERE employee_id = :id)
                OR EXISTS (SELECT 1 FROM performance_reviews WHERE employee_id = :id OR reviewer_employee_id = :id)
                OR EXISTS (SELECT 1 FROM user_accounts WHERE employee_id = :id)
                OR EXISTS (SELECT 1 FROM departments WHERE manager_employee_id = :id)
        """), {"id": employee_id}).scalar()
        if related:
            db.session.rollback()
            flash('Employee cannot be deleted while related records exist.', 'error')
            return redirect(url_for('employees'))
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

        flash('Employee deleted.', 'success')
        return redirect("/employees")

    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Employee deletion failed")
        flash('Employee could not be deleted. Related records may prevent deletion.', 'error')
        return redirect(url_for('employees'))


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
@admin_required
def db_test():
    try:
        db.session.execute(text("SELECT 1"))
        return "PostgreSQL connection successful!"
    except SQLAlchemyError:
        app.logger.exception("Database connection failed")
        return "Database connection failed. Check the VS Code terminal."


# Table and column names are selected exclusively from this server-side allowlist.
MODULES = {
    "departments": ("departments", "department_id", ["department_name", "location", "manager_employee_id"]),
    "positions": ("job_positions", "position_id", ["position_name", "description", "min_salary", "max_salary"]),
    "attendance": ("attendance", "attendance_id", ["employee_id", "attendance_date", "check_in_time", "check_out_time", "status"]),
    "leave": ("leave_requests", "leave_request_id", ["employee_id", "leave_type", "start_date", "end_date", "status", "approved_by_employee_id"]),
    "payroll": ("payroll", "payroll_id", ["employee_id", "pay_period", "base_salary", "bonus", "deduction"]),
    "performance": ("performance_reviews", "review_id", ["employee_id", "reviewer_employee_id", "review_date", "score", "comments"]),
    "accounts": ("user_accounts", "user_id", ["employee_id", "username", "role"]),
}

# Display queries are fixed server-side; record IDs remain available only for URLs.
DISPLAY = {
    'departments': ("SELECT t.department_id AS record_id, t.department_name, t.location, m.first_name || ' ' || m.last_name AS manager, (SELECT count(*) FROM employees x WHERE x.department_id=t.department_id) AS employees FROM departments t LEFT JOIN employees m ON m.employee_id=t.manager_employee_id", ['department_name','location','manager','employees']),
    'positions': ("SELECT t.position_id AS record_id, t.position_name, t.description, t.min_salary, t.max_salary, (SELECT count(*) FROM employees x WHERE x.position_id=t.position_id) AS employees FROM job_positions t", ['position_name','description','min_salary','max_salary','employees']),
    'attendance': ("SELECT t.attendance_id AS record_id, t.employee_id AS owner_id, e.first_name || ' ' || e.last_name AS employee, t.attendance_date, t.check_in_time, t.check_out_time, t.status FROM attendance t JOIN employees e ON e.employee_id=t.employee_id", ['employee','attendance_date','check_in_time','check_out_time','status']),
    'leave': ("SELECT t.leave_request_id AS record_id, t.employee_id AS owner_id, e.first_name || ' ' || e.last_name AS employee, t.leave_type, t.start_date, t.end_date, t.status, a.first_name || ' ' || a.last_name AS approved_by FROM leave_requests t JOIN employees e ON e.employee_id=t.employee_id LEFT JOIN employees a ON a.employee_id=t.approved_by_employee_id", ['employee','leave_type','start_date','end_date','status','approved_by']),
    'payroll': ("SELECT t.payroll_id AS record_id, t.employee_id AS owner_id, e.first_name || ' ' || e.last_name AS employee, t.pay_period, t.base_salary, t.bonus, t.deduction, t.net_salary FROM payroll t JOIN employees e ON e.employee_id=t.employee_id", ['employee','pay_period','base_salary','bonus','deduction','net_salary']),
    'performance': ("SELECT t.review_id AS record_id, t.employee_id AS owner_id, e.first_name || ' ' || e.last_name AS employee, r.first_name || ' ' || r.last_name AS reviewer, t.review_date, t.score, t.comments FROM performance_reviews t JOIN employees e ON e.employee_id=t.employee_id JOIN employees r ON r.employee_id=t.reviewer_employee_id", ['employee','reviewer','review_date','score','comments']),
    'accounts': ("SELECT t.user_id AS record_id, t.employee_id AS owner_id, e.first_name || ' ' || e.last_name AS employee, t.username, t.role FROM user_accounts t JOIN employees e ON e.employee_id=t.employee_id", ['employee','username','role']),
}

# Name remains primary; the existing database key disambiguates duplicate names.
for module, (sql, columns) in DISPLAY.items():
    for alias in ('e', 'm', 'a', 'r'):
        full_name = f"{alias}.first_name || ' ' || {alias}.last_name"
        identity = (full_name + f" || ' — EMP-' || lpad({alias}.employee_id::text, "
                    f"greatest(3,length({alias}.employee_id::text)), '0')")
        sql = sql.replace(full_name, identity)
    DISPLAY[module] = (sql, columns)

FILTER_FIELDS = {
    'departments': ['manager'], 'positions': [],
    'attendance': ['employee', 'status'],
    'leave': ['employee', 'leave_type', 'status'],
    'payroll': ['employee', 'pay_period'],
    'performance': ['employee'], 'accounts': ['employee', 'role'],
}

@app.route('/modules/<name>')
@login_required
def module_list(name):
    if name not in MODULES:
        abort(404)
    table, pk, fields = MODULES[name]
    admin = session.get('role') == 'ADMIN'
    if not admin and name in ('accounts',):
        abort(403)
    query, columns = DISPLAY[name]
    where = ''
    params = {}
    if not admin and name in ('attendance', 'leave', 'payroll', 'performance'):
        where = ' WHERE t.employee_id = :employee_id'
        params['employee_id'] = session['employee_id']
    rows = db.session.execute(text(f"{query}{where} ORDER BY t.{pk}"), params).mappings().all()
    total_count = len(rows)
    term = request.args.get('q', '').strip().casefold()
    filters = {field: request.args.get(field, '').strip() for field in FILTER_FIELDS[name]}
    options = {field: sorted({str(row[field]) for row in rows if row[field] is not None})
               for field in FILTER_FIELDS[name] if field in ('status', 'role')}
    rows = [row for row in rows if
            (not term or term in ' '.join(str(row[col] or '') for col in columns).casefold()) and
            all(not value or value.casefold() in str(row[field] or '').casefold() for field, value in filters.items())]
    date_field = {'attendance': 'attendance_date', 'leave': 'start_date', 'performance': 'review_date'}.get(name)
    date_from = request.args.get('date_from', '').strip() if date_field else ''
    date_to = request.args.get('date_to', '').strip() if date_field else ''
    date_error = None
    try:
        start = date.fromisoformat(date_from) if date_from else None
        end = date.fromisoformat(date_to) if date_to else None
        if start and end and start > end:
            raise ValueError()
    except ValueError:
        start = end = None
        date_error = 'Enter a valid date range with the start on or before the end.'
        rows = []
    if date_field and not date_error:
        rows = [row for row in rows if (not start or (row['end_date'] if name == 'leave' else row[date_field]) >= start)
                and (not end or row[date_field] <= end)]
    sort_by = request.args.get('sort', '')
    direction = request.args.get('direction', 'asc')
    allowed = set(columns) - {'comments', 'description'}
    if 'employee' in columns:
        allowed.add('employee_number')
    if sort_by in allowed and direction in ('asc', 'desc'):
        rows = sort_records(rows, (lambda row: row.get('owner_id')) if sort_by == 'employee_number' else (lambda row: row[sort_by]), direction)
    return render_template('module.html', name=name, columns=columns, rows=rows, admin=admin,
                           total_count=total_count, term=term, filters=filters, filter_options=options,
                           date_field=date_field, date_from=date_from, date_to=date_to, date_error=date_error, sortable=allowed)

@app.route('/modules/<name>/add', methods=['GET', 'POST'])
@app.route('/modules/<name>/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
def module_edit(name, record_id=None):
    if name not in MODULES:
        abort(404)
    admin = session.get('role') == 'ADMIN'
    if not admin and name != 'leave':
        abort(403)
    table, pk, all_fields = MODULES[name]
    fields = list(all_fields) if admin else ['leave_type', 'start_date', 'end_date']
    choices = {}
    employee_fields = {'employee_id', 'manager_employee_id', 'approved_by_employee_id', 'reviewer_employee_id'}
    if employee_fields.intersection(fields):
        employees = db.session.execute(text("SELECT e.employee_id, e.first_name || ' ' || e.last_name || ' — EMP-' || lpad(e.employee_id::text, greatest(3,length(e.employee_id::text)), '0') || ' — ' || d.department_name AS label FROM employees e JOIN departments d ON d.department_id=e.department_id ORDER BY e.first_name, e.last_name, e.employee_id")).all()
        choices = {field: employees for field in employee_fields.intersection(fields)}
    record = None
    if record_id is not None:
        where = f'{pk} = :id'
        params = {'id': record_id}
        if not admin:
            where += " AND employee_id = :owner AND status = 'PENDING'"
            params['owner'] = session['employee_id']
        record = db.session.execute(text(f"SELECT {', '.join(all_fields)} FROM {table} WHERE {where}"), params).mappings().first()
        if not record:
            abort(404)
    if request.method == 'POST':
        values = {field: request.form.get(field, '').strip() or None for field in fields}
        errors = {}
        optional = {'location', 'manager_employee_id', 'approved_by_employee_id', 'description', 'min_salary', 'max_salary', 'check_in_time', 'check_out_time', 'comments'}
        for field in fields:
            if field not in optional and not values[field]:
                errors[field] = 'This field is required.'
            if values[field] and field.endswith('_date'):
                try:
                    date.fromisoformat(values[field])
                except ValueError:
                    errors[field] = 'Enter a valid date.'
            if values[field] and field in ('min_salary', 'max_salary', 'base_salary', 'bonus', 'deduction', 'score'):
                try:
                    amount = Decimal(values[field])
                    if not amount.is_finite() or amount < 0 or (field == 'score' and amount > 5):
                        errors[field] = 'Enter a valid non-negative value' + (' up to 5.' if field == 'score' else '.')
                except InvalidOperation:
                    errors[field] = 'Enter a valid number.'
        if name == 'leave' and values.get('start_date') and values.get('end_date') and not errors.get('start_date') and not errors.get('end_date') and values['end_date'] < values['start_date']:
            errors['end_date'] = 'End date must be on or after the start date.'
        if name == 'positions' and values.get('min_salary') and values.get('max_salary') and not errors.get('min_salary') and not errors.get('max_salary') and Decimal(values['min_salary']) > Decimal(values['max_salary']):
            errors['max_salary'] = 'Maximum salary must be at least the minimum.'
        if name == 'attendance' and values.get('check_in_time') and values.get('check_out_time') and values['check_out_time'] < values['check_in_time']:
            errors['check_out_time'] = 'Check-out cannot be earlier than check-in on the same day.'
        if errors:
            flash('Please correct the highlighted fields.', 'error')
            return render_template('module_form.html', name=name, fields=fields, record=values, editing=record_id is not None, choices=choices, errors=errors), 400
        if not admin and record_id is None:
            values.update(employee_id=session['employee_id'], status='PENDING', approved_by_employee_id=None)
        if name == 'accounts':
            password = request.form.get('password', '')
            if (record_id is None or password) and len(password) < 10:
                flash('Password must contain at least 10 characters.', 'error')
                return render_template('module_form.html', name=name, fields=fields, record=values, editing=record_id is not None, choices=choices, errors={'password': 'Use at least 10 characters.'}), 400
            if password:
                values['password'] = password
        try:
            if name == 'leave':
                owner = values.get('employee_id') if admin or record_id is None else session['employee_id']
                new_status = values.get('status') if admin or record_id is None else record['status']
                if new_status != 'REJECTED':
                    # Serialize overlapping creates/edits for the same employee without changing the schema.
                    exists = db.session.execute(text('SELECT employee_id FROM employees WHERE employee_id=:owner FOR UPDATE'), {'owner': owner}).first()
                    if not exists:
                        db.session.rollback()
                        flash('Please select an existing employee.', 'error')
                        return render_template('module_form.html', name=name, fields=fields, record=values, editing=record_id is not None, choices=choices, errors={'employee_id': 'Select an existing employee.'}), 400
                    overlap = db.session.execute(text("""
                        SELECT 1 FROM leave_requests
                        WHERE employee_id=:owner AND status IN ('PENDING','APPROVED')
                          AND start_date <= :end_date AND end_date >= :start_date
                          AND leave_request_id <> COALESCE(CAST(:record_id AS integer), -1)
                        LIMIT 1
                    """), {'owner': owner, 'start_date': values['start_date'], 'end_date': values['end_date'], 'record_id': record_id}).first()
                    if overlap:
                        db.session.rollback()
                        flash('These dates overlap an existing pending or approved leave request.', 'error')
                        return render_template('module_form.html', name=name, fields=fields, record=values, editing=record_id is not None, choices=choices, errors={'start_date': 'Choose dates that do not overlap an active request.'}), 400
            if name == 'accounts' and record_id is not None:
                db.session.execute(text("SELECT pg_advisory_xact_lock(34116)"))
                target = db.session.execute(text("SELECT role FROM user_accounts WHERE user_id = :id FOR UPDATE"), {'id': record_id}).scalar()
                if record_id == session['user_id'] and values.get('employee_id') != str(session['employee_id']):
                    db.session.rollback()
                    flash('Your own administrator account must remain linked to your employee record.', 'error')
                    return render_template('module_form.html', name=name, fields=fields, record=values, editing=True, choices=choices)
                if target == 'ADMIN' and values.get('role') != 'ADMIN':
                    count = db.session.execute(text("SELECT count(*) FROM user_accounts WHERE role = 'ADMIN'")).scalar()
                    if record_id == session['user_id'] or count <= 1:
                        db.session.rollback()
                        flash('Your account and the last administrator must retain administrator access.', 'error')
                        return render_template('module_form.html', name=name, fields=fields, record=values, editing=True, choices=choices)
            cols = [f for f in values if f != 'password']
            if record_id is None:
                names = cols + (['password_hash'] if 'password' in values else [])
                args = [':' + f for f in cols] + (["crypt(:password, gen_salt('bf'))"] if 'password' in values else [])
                query = f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join(args)})"
            else:
                assignments = [f'{f} = :{f}' for f in cols]
                if 'password' in values:
                    assignments.append("password_hash = crypt(:password, gen_salt('bf'))")
                query = f"UPDATE {table} SET {', '.join(assignments)} WHERE {pk} = :record_id"
                values['record_id'] = record_id
                if not admin:
                    query += " AND employee_id = :owner AND status = 'PENDING'"
                    values['owner'] = session['employee_id']
            result = db.session.execute(text(query), values)
            if record_id is not None and not admin and result.rowcount != 1:
                db.session.rollback()
                abort(404)
            db.session.commit()
            flash('Record saved.', 'success')
            return redirect('/modules/' + name)
        except IntegrityError as error:
            db.session.rollback()
            constraint = getattr(getattr(error.orig, 'diag', None), 'constraint_name', '')
            messages = {'user_accounts_username_key': 'This username is already in use.',
                        'user_accounts_employee_id_key': 'This employee already has an account.',
                        'uq_attendance_employee_date': 'This employee already has attendance for that date.',
                        'uq_payroll_employee_period': 'This employee already has payroll for that period.',
                        'chk_leave_dates': 'End date must be on or after the start date.',
                        'chk_position_salary_range': 'Minimum salary cannot exceed maximum salary.',
                        'chk_attendance_times': 'Check-out cannot be earlier than check-in on the same day.',
                        'chk_review_not_self': 'An employee cannot review themselves.'}
            message = messages.get(constraint, 'Unable to save. Check the values and related records.')
            affected = {'user_accounts_username_key': 'username', 'user_accounts_employee_id_key': 'employee_id',
                        'uq_attendance_employee_date': 'attendance_date', 'uq_payroll_employee_period': 'pay_period',
                        'chk_leave_dates': 'end_date', 'chk_position_salary_range': 'max_salary',
                        'chk_attendance_times': 'check_out_time', 'chk_review_not_self': 'reviewer_employee_id'}.get(constraint)
            if affected:
                errors[affected] = message
            flash(message, 'error')
            record = values
        except SQLAlchemyError:
            db.session.rollback()
            flash('Unable to save. Check required fields, values, and related records.', 'error')
            record = values
    return render_template('module_form.html', name=name, fields=fields, record=record, editing=record_id is not None, choices=choices, errors=errors if request.method == 'POST' else {})

@app.route('/modules/leave/<int:record_id>/decision', methods=['POST'])
@admin_required
def leave_decision(record_id):
    status = request.form.get('status')
    if status not in ('APPROVED', 'REJECTED'):
        abort(400)
    try:
        result = db.session.execute(text("UPDATE leave_requests SET status=:status, approved_by_employee_id=:approver WHERE leave_request_id=:id AND status='PENDING' AND employee_id <> :approver"), {'status': status, 'approver': session['employee_id'], 'id': record_id})
        db.session.commit()
        flash('Decision saved.' if result.rowcount else 'Request is not pending or cannot be decided by its owner.', 'success' if result.rowcount else 'error')
    except SQLAlchemyError:
        db.session.rollback()
        flash('Unable to save the decision.', 'error')
    return redirect(url_for('module_list', name='leave'))

@app.route('/modules/leave/<int:record_id>/cancel', methods=['POST'])
@login_required
def cancel_leave(record_id):
    if session.get('role') != 'USER':
        abort(403)
    try:
        result = db.session.execute(text("DELETE FROM leave_requests WHERE leave_request_id = :id AND employee_id = :owner AND status = 'PENDING'"), {'id': record_id, 'owner': session['employee_id']})
        if result.rowcount != 1:
            db.session.rollback()
            abort(404)
        db.session.commit()
        flash('Leave request cancelled.', 'success')
    except SQLAlchemyError:
        db.session.rollback()
        flash('Unable to cancel the leave request.', 'error')
    return redirect(url_for('module_list', name='leave'))

@app.route('/modules/<name>/<int:record_id>/delete', methods=['POST'])
@admin_required
def module_delete(name, record_id):
    if name not in MODULES:
        abort(404)
    if name == 'accounts' and record_id == session['user_id']:
        flash('You cannot delete your own account.', 'error')
        return redirect('/modules/accounts')
    table, pk, _ = MODULES[name]
    try:
        if name == 'accounts':
            db.session.execute(text("SELECT pg_advisory_xact_lock(34116)"))
            target = db.session.execute(text("SELECT role FROM user_accounts WHERE user_id = :id FOR UPDATE"), {'id': record_id}).scalar()
            if target == 'ADMIN' and db.session.execute(text("SELECT count(*) FROM user_accounts WHERE role = 'ADMIN'")).scalar() <= 1:
                db.session.rollback()
                flash('The last administrator account cannot be deleted.', 'error')
                return redirect('/modules/accounts')
        db.session.execute(text(f'DELETE FROM {table} WHERE {pk} = :id'), {'id': record_id})
        db.session.commit()
        flash('Record deleted.', 'success')
    except SQLAlchemyError:
        db.session.rollback()
        flash('Record cannot be deleted because it is in use.', 'error')
    return redirect('/modules/' + name)

@app.route('/profile')
@login_required
def profile():
    row = db.session.execute(text('SELECT employee_id, first_name, last_name, email, phone_number, hire_date, current_salary FROM employees WHERE employee_id = :id'), {'id': session['employee_id']}).mappings().first()
    if not row:
        abort(404)
    profile_row = dict(row)
    profile_row['employee_number'] = employee_number(profile_row.pop('employee_id'))
    return render_template('module.html', name='My profile', columns=['employee_number'] + [key for key in profile_row if key != 'employee_number'], rows=[profile_row], admin=False)

@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(500)
def styled_error(error):
    code = error.code
    headings = {403: 'Access denied', 404: 'Page not found', 500: 'Something went wrong'}
    messages = {403: 'You do not have permission to view this page.', 404: 'The page or record could not be found.', 500: 'Please try again or contact an administrator.'}
    if code == 500:
        db.session.rollback()
    return render_template('error.html', code=code, heading=headings[code], message=messages[code]), code


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
