
-- 1. departments (initially no manager_employee_id)

INSERT INTO departments
(department_id, department_name, location)
VALUES
(1, 'Information Technology', 'Ankara'),
(2, 'Human Resources', 'Istanbul'),
(3, 'Finance', 'Ankara'),
(4, 'Marketing', 'Izmir');

-- 2. job_positions
INSERT INTO job_positions
(position_id, position_name, description,
 min_salary, max_salary)
VALUES
(1, 'Software Engineer',
 'Develops and maintains software applications',
 40000, 90000),

(2, 'HR Specialist',
 'Manages recruitment and employee relations',
 30000, 60000),

(3, 'Accountant',
 'Manages financial records and reporting',
 35000, 70000),

(4, 'Marketing Specialist',
 'Plans marketing campaigns',
 30000, 65000),

(5, 'Department Manager',
 'Supervises department operations',
 60000, 120000);

-- 3. employees

INSERT INTO employees
(employee_id, first_name, last_name, email,
 phone_number, hire_date, current_salary,
 department_id, position_id)
VALUES
(1, 'Ahmet', 'Yilmaz', 'ahmet@example.com',
 '05001111111', '2022-05-10', 65000, 1, 1),

(2, 'Ayse', 'Demir', 'ayse@example.com',
 '05002222222', '2021-03-15', 58000, 2, 2),

(3, 'Mehmet', 'Kaya', 'mehmet@example.com',
 '05003333333', '2023-01-20', 55000, 3, 3),

(4, 'Zeynep', 'Celik', 'zeynep@example.com',
 '05004444444', '2020-09-01', 60000, 4, 4),

(5, 'Can', 'Arslan', 'can@example.com',
 '05005555555', '2019-07-12', 95000, 1, 5),

(6, 'Elif', 'Sahin', 'elif@example.com',
 '05006666666', '2022-11-05', 75000, 1, 1),

(7, 'Burak', 'Aydin', 'burak@example.com',
 '05007777777', '2018-04-10', 85000, 2, 5),

(8, 'Selin', 'Koc', 'selin@example.com',
 '05008888888', '2023-06-01', 48000, 4, 4),

(9, 'Emre', 'Yildiz', 'emre@example.com',
 '05009999999', '2021-08-17', 68000, 3, 3),

(10, 'Deniz', 'Kurt', 'deniz@example.com',
 '05001010101', '2020-02-25', 90000, 3, 5),

(11, 'Mert', 'Ozdemir', 'mert@example.com',
 '05001212121', '2024-01-08', 45000, 1, 1),

(12, 'Ece', 'Polat', 'ece@example.com',
 '05001313131', '2022-10-14', 78000, 4, 5);

-- 4. UPDATE departments SET manager_employee_id 

UPDATE departments
SET manager_employee_id = 5
WHERE department_id = 1;

UPDATE departments
SET manager_employee_id = 7
WHERE department_id = 2;

UPDATE departments
SET manager_employee_id = 10
WHERE department_id = 3;

UPDATE departments
SET manager_employee_id = 12
WHERE department_id = 4;

-- 5. attendance, leave_requests, payroll, performance_reviews, user_accounts
    INSERT INTO attendance
(employee_id, attendance_date,
 check_in_time, check_out_time, status)
VALUES
(1, '2026-11-18', '08:55', '18:00', 'PRESENT'),
(2, '2026-11-18', '09:00', '18:00', 'PRESENT'),
(3, '2026-11-18', '09:15', '18:10', 'LATE'),
(4, '2026-11-18', '08:45', '17:45', 'PRESENT'),
(5, '2026-11-18', '08:30', '17:30', 'PRESENT'),
(6, '2026-11-18', '09:00', '18:00', 'PRESENT'),
(7, '2026-11-18', NULL, NULL, 'ABSENT'),
(8, '2026-11-18', '08:50', '17:50', 'PRESENT'),
(9, '2026-11-19', '09:00', '18:00', 'PRESENT'),
(10, '2026-11-19', '08:40', '17:40', 'PRESENT'),
(11, '2026-11-19', '09:25', '18:00', 'LATE'),
(12, '2026-11-19', '09:00', '18:00', 'PRESENT');

INSERT INTO attendance
(employee_id, attendance_date,
 check_in_time, check_out_time, status)
VALUES
(1, '2026-11-19', '09:00', '18:00', 'PRESENT'),
(2, '2026-11-19', '09:20', '18:00', 'LATE'),
(3, '2026-11-19', '08:45', '17:30', 'PRESENT'),
(4, '2026-11-19', '09:00', '18:00', 'PRESENT'),
(5, '2026-11-19', '08:30', '17:30', 'PRESENT'),
(6, '2026-11-19', NULL, NULL, 'ABSENT'),
(7, '2026-11-19', '09:10', '18:00', 'LATE'),
(8, '2026-11-19', '08:50', '17:45', 'PRESENT');

INSERT INTO leave_requests
(employee_id, leave_type, start_date,
 end_date, status, approved_by_employee_id)
VALUES
(7, 'Annual Leave', '2026-12-07',
 '2026-12-11', 'APPROVED', 5),

(8, 'Sick Leave', '2026-11-24',
 '2026-11-26', 'PENDING', NULL),

(9, 'Personal Leave', '2026-12-02',
 '2026-12-03', 'APPROVED', 10),

(11, 'Annual Leave', '2026-12-14',
 '2026-12-18', 'REJECTED', 5),

(12, 'Annual Leave', '2027-01-04',
 '2027-01-08', 'PENDING', NULL);

 INSERT INTO leave_requests
(employee_id, leave_type, start_date,
 end_date, status, approved_by_employee_id)
VALUES
(1, 'Annual Leave', '2026-12-01',
 '2026-12-05', 'APPROVED', 5),

(2, 'Sick Leave', '2026-11-23',
 '2026-11-25', 'PENDING', NULL),

(3, 'Annual Leave', '2026-12-10',
 '2026-12-15', 'APPROVED', 10),

(4, 'Annual Leave', '2026-12-20',
 '2026-12-25', 'REJECTED', 12),

(6, 'Personal Leave', '2026-12-03',
 '2026-12-04', 'PENDING', NULL);


 INSERT INTO payroll
(employee_id, pay_period, base_salary,
 bonus, deduction)
VALUES
(1, '2026-10', 65000, 3000, 1000),
(2, '2026-10', 58000, 2000, 500),
(3, '2026-10', 55000, 1000, 750),
(4, '2026-10', 60000, 2500, 1000),
(5, '2026-10', 95000, 8000, 2000),
(6, '2026-10', 75000, 4000, 1500),
(7, '2026-10', 85000, 5000, 1200),
(8, '2026-10', 48000, 1500, 500);

INSERT INTO payroll
(employee_id, pay_period, base_salary,
 bonus, deduction)
VALUES
(1, '2026-11', 65000, 5000, 1000),
(2, '2026-11', 58000, 3000, 500),
(3, '2026-11', 55000, 2000, 750),
(4, '2026-11', 60000, 4000, 1000),
(5, '2026-11', 95000, 10000, 2000),
(6, '2026-11', 75000, 5000, 1500),
(7, '2026-11', 85000, 7000, 1200),
(8, '2026-11', 48000, 2000, 500);


INSERT INTO performance_reviews
(employee_id, reviewer_employee_id,
 review_date, score, comments)
VALUES
(9, 10, '2026-11-15', 4.30,
 'Strong financial analysis skills'),

(11, 5, '2026-11-16', 3.90,
 'Good progress in software development');

 INSERT INTO performance_reviews
(employee_id, reviewer_employee_id,
 review_date, score, comments)
VALUES
(1, 5, '2026-11-10', 4.50,
 'Excellent software development skills'),

(2, 7, '2026-11-11', 4.20,
 'Good communication and teamwork'),

(3, 10, '2026-11-12', 3.80,
 'Meets financial reporting expectations'),

(4, 12, '2026-11-13', 4.60,
 'Excellent marketing performance'),

(6, 5, '2026-11-14', 4.90,
 'Outstanding technical contributions');




 CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO user_accounts
(employee_id, username, password_hash, role)
VALUES
(1, 'ahmet',
 crypt('TestAhmet123!', gen_salt('bf')), 'USER'),

(2, 'ayse',
 crypt('TestAyse123!', gen_salt('bf')), 'USER'),

(5, 'can',
 crypt('TestCan123!', gen_salt('bf')), 'ADMIN');


-- SET VALUE 

-- ==========================================
-- RESET SERIAL SEQUENCES
-- ==========================================

-- Departments
SELECT setval(
    pg_get_serial_sequence('departments', 'department_id'),
    (SELECT MAX(department_id) FROM departments)
);

-- Job Positions
SELECT setval(
    pg_get_serial_sequence('job_positions', 'position_id'),
    (SELECT MAX(position_id) FROM job_positions)
);

-- Employees
SELECT setval(
    pg_get_serial_sequence('employees', 'employee_id'),
    (SELECT MAX(employee_id) FROM employees)
);
