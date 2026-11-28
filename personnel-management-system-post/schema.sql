-- ============================================================
-- PERSONNEL INFORMATION MANAGEMENT SYSTEM - DATABASE SCHEMA
-- PostgreSQL 17 | 8 tables from ER diagram | No sample records
-- Runs automatically only on the FIRST initialization of volume.
-- ============================================================

-- 1. DEPARTMENTS (manager FK added after employees to resolve cycle)
CREATE TABLE departments (
    department_id SERIAL PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(100),
    manager_employee_id INT
);

-- 2. JOB POSITIONS
CREATE TABLE job_positions (
    position_id SERIAL PRIMARY KEY,
    position_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    min_salary NUMERIC(10,2) CHECK (min_salary >= 0),
    max_salary NUMERIC(10,2) CHECK (max_salary >= 0),
    CONSTRAINT chk_position_salary_range CHECK (
        min_salary IS NULL OR max_salary IS NULL OR min_salary <= max_salary
    )
);

-- 3. EMPLOYEES
CREATE TABLE employees (
    employee_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone_number VARCHAR(20),
    hire_date DATE NOT NULL,
    current_salary NUMERIC(10,2) NOT NULL CHECK (current_salary >= 0),
    department_id INT NOT NULL REFERENCES departments(department_id) ON DELETE RESTRICT,
    position_id INT NOT NULL REFERENCES job_positions(position_id) ON DELETE RESTRICT
);

-- Department manager references an existing employee.
ALTER TABLE departments
    ADD CONSTRAINT fk_department_manager
    FOREIGN KEY (manager_employee_id) REFERENCES employees(employee_id)
    ON DELETE SET NULL;

-- 4. ATTENDANCE
CREATE TABLE attendance (
    attendance_id SERIAL PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    attendance_date DATE NOT NULL,
    check_in_time TIME,
    check_out_time TIME,
    status VARCHAR(20) NOT NULL DEFAULT 'PRESENT'
        CHECK (status IN ('PRESENT','ABSENT','LATE','ON_LEAVE')),
    CONSTRAINT uq_attendance_employee_date UNIQUE (employee_id, attendance_date),
    CONSTRAINT chk_attendance_times CHECK (
        check_in_time IS NULL OR check_out_time IS NULL OR check_out_time >= check_in_time
    )
);

-- 5. LEAVE REQUESTS
CREATE TABLE leave_requests (
    leave_request_id SERIAL PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    leave_type VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING','APPROVED','REJECTED')),
    approved_by_employee_id INT REFERENCES employees(employee_id) ON DELETE SET NULL,
    CONSTRAINT chk_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_leave_approver CHECK (
        approved_by_employee_id IS NULL OR approved_by_employee_id <> employee_id
    )
);

-- 6. PAYROLL
CREATE TABLE payroll (
    payroll_id SERIAL PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(employee_id) ON DELETE RESTRICT,
    pay_period VARCHAR(20) NOT NULL,  -- example: 2026-11
    base_salary NUMERIC(10,2) NOT NULL CHECK (base_salary >= 0),
    bonus NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (bonus >= 0),
    deduction NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (deduction >= 0),
    net_salary NUMERIC(10,2) GENERATED ALWAYS AS
        (base_salary + bonus - deduction) STORED,
    CONSTRAINT uq_payroll_employee_period UNIQUE (employee_id, pay_period),
    CONSTRAINT chk_payroll_net_nonnegative CHECK (base_salary + bonus >= deduction)
);

-- 7. PERFORMANCE REVIEWS
CREATE TABLE performance_reviews (
    review_id SERIAL PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    reviewer_employee_id INT NOT NULL REFERENCES employees(employee_id) ON DELETE RESTRICT,
    review_date DATE NOT NULL,
    score NUMERIC(3,2) NOT NULL CHECK (score BETWEEN 0 AND 5),
    comments TEXT,
    CONSTRAINT chk_review_not_self CHECK (employee_id <> reviewer_employee_id)
);

-- 8. USER ACCOUNTS
-- Passwords must be generated and verified as hashes in the future web app.
CREATE TABLE user_accounts (
    user_id SERIAL PRIMARY KEY,
    employee_id INT NOT NULL UNIQUE REFERENCES employees(employee_id) ON DELETE CASCADE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'USER'
        CHECK (role IN ('ADMIN','USER'))
);

-- Indexes for common joins and filtering
CREATE INDEX idx_employees_department ON employees(department_id);
CREATE INDEX idx_employees_position ON employees(position_id);
CREATE INDEX idx_attendance_employee ON attendance(employee_id);
CREATE INDEX idx_leave_requests_employee ON leave_requests(employee_id);
CREATE INDEX idx_payroll_employee ON payroll(employee_id);
CREATE INDEX idx_reviews_employee ON performance_reviews(employee_id);

COMMENT ON COLUMN departments.manager_employee_id IS 'Employee who manages this department; may be NULL initially.';
COMMENT ON COLUMN employees.current_salary IS 'Current salary; payroll stores historical salary for each pay period.';
COMMENT ON COLUMN user_accounts.password_hash IS 'Store a properly salted password hash, never a plaintext password.';
