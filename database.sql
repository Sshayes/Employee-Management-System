-- =====================================================================
--  Employee Management System - MySQL schema + sample data
--  Run with:  mysql -u root -p < database.sql
--  NOTE: This script DROPS and recreates the database. Do not run it
--        against a database whose data you want to keep.
-- =====================================================================

DROP DATABASE IF EXISTS employee_management;
CREATE DATABASE employee_management
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE employee_management;

-- ---------------------------------------------------------------------
-- admin : people who can log in to the dashboard
-- (No admin row is inserted here. Create one securely with:
--      flask --app app create-admin )
-- ---------------------------------------------------------------------
CREATE TABLE admin (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    username      VARCHAR(50)  NOT NULL,
    email         VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_admin_username (username),
    UNIQUE KEY uq_admin_email (email)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- departments
-- ---------------------------------------------------------------------
CREATE TABLE departments (
    department_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    department_name VARCHAR(100) NOT NULL,
    description     VARCHAR(255) NULL,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (department_id),
    UNIQUE KEY uq_department_name (department_name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- employees
-- ON DELETE RESTRICT: MySQL itself refuses to delete a department that
-- still has employees (the app also checks this and shows a message).
-- ---------------------------------------------------------------------
CREATE TABLE employees (
    employee_id   INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    full_name     VARCHAR(100)  NOT NULL,
    email         VARCHAR(120)  NOT NULL,
    phone         VARCHAR(15)   NOT NULL,
    gender        ENUM('Male', 'Female', 'Other') NOT NULL,
    date_of_birth DATE          NOT NULL,
    department_id INT UNSIGNED  NOT NULL,
    designation   VARCHAR(100)  NOT NULL,
    salary        DECIMAL(10,2) NOT NULL,
    joining_date  DATE          NOT NULL,
    address       VARCHAR(255)  NOT NULL,
    created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (employee_id),
    UNIQUE KEY uq_employee_email (email),
    KEY idx_employee_name (full_name),
    KEY idx_employee_department (department_id),
    CONSTRAINT fk_employee_department
        FOREIGN KEY (department_id)
        REFERENCES departments (department_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_salary_positive CHECK (salary >= 0)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Sample departments
-- ---------------------------------------------------------------------
INSERT INTO departments (department_name, description) VALUES
('Human Resources',        'Recruitment, onboarding, payroll and employee welfare'),
('Information Technology', 'Software development, infrastructure and IT support'),
('Finance',                'Accounting, budgeting and financial reporting'),
('Marketing',              'Brand, campaigns, digital marketing and research'),
('Sales',                  'Client acquisition, account management and revenue');

-- ---------------------------------------------------------------------
-- Sample employees (12 rows across all departments)
-- ---------------------------------------------------------------------
INSERT INTO employees
    (full_name, email, phone, gender, date_of_birth, department_id,
     designation, salary, joining_date, address)
VALUES
('Aarav Sharma',   'aarav.sharma@example.com',   '9876543210', 'Male',   '1994-03-12', 2, 'Senior Software Engineer', 95000.00, '2021-06-01', '12 MG Road, Bengaluru, Karnataka'),
('Priya Nair',     'priya.nair@example.com',     '9823456710', 'Female', '1996-07-25', 1, 'HR Manager',               72000.00, '2020-02-15', '45 Marine Drive, Kochi, Kerala'),
('Rohan Mehta',    'rohan.mehta@example.com',    '9812345678', 'Male',   '1992-11-05', 3, 'Finance Manager',          88000.00, '2019-09-10', '8 Park Street, Kolkata, West Bengal'),
('Sneha Kulkarni', 'sneha.kulkarni@example.com', '9898989898', 'Female', '1998-01-19', 4, 'Digital Marketing Executive', 48000.00, '2022-04-18', '22 FC Road, Pune, Maharashtra'),
('Vikram Singh',   'vikram.singh@example.com',   '9765432109', 'Male',   '1990-05-30', 5, 'Sales Manager',            82000.00, '2018-08-01', '5 Connaught Place, New Delhi, Delhi'),
('Fatima Sheikh',  'fatima.sheikh@example.com',  '9700011122', 'Female', '1999-09-09', 2, 'Junior Python Developer',  42000.00, '2023-07-03', '17 Bandra West, Mumbai, Maharashtra'),
('Karan Patel',    'karan.patel@example.com',    '9811122233', 'Male',   '1997-12-14', 2, 'Database Administrator',   65000.00, '2021-11-22', '9 CG Road, Ahmedabad, Gujarat'),
('Ananya Iyer',    'ananya.iyer@example.com',    '9844455566', 'Female', '1995-04-02', 3, 'Accountant',               52000.00, '2022-01-10', '30 T Nagar, Chennai, Tamil Nadu'),
('Rahul Verma',    'rahul.verma@example.com',    '9855566677', 'Male',   '1993-08-21', 5, 'Sales Executive',          45000.00, '2023-02-01', '14 Hazratganj, Lucknow, Uttar Pradesh'),
('Meera Joshi',    'meera.joshi@example.com',    '9866677788', 'Female', '2000-02-28', 1, 'HR Executive',             38000.00, '2024-01-15', '3 Civil Lines, Jaipur, Rajasthan'),
('Arjun Reddy',    'arjun.reddy@example.com',    '9877788899', 'Male',   '1991-10-17', 4, 'Marketing Manager',        78000.00, '2020-10-05', '21 Banjara Hills, Hyderabad, Telangana'),
('Neha Gupta',     'neha.gupta@example.com',     '9888899900', 'Female', '1997-06-11', 2, 'Frontend Developer',       58000.00, '2024-05-20', '6 Sector 17, Chandigarh, Punjab');
