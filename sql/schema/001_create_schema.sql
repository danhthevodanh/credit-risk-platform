CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS risk;

CREATE TABLE IF NOT EXISTS raw.customers (
    customer_id BIGINT PRIMARY KEY,
    birth_date DATE NOT NULL,
    employment_status VARCHAR(50) NOT NULL,
    annual_income NUMERIC(15,2) NOT NULL CHECK (annual_income > 0),
    credit_score INTEGER NOT NULL CHECK (credit_score BETWEEN 300 AND 850),
    region VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.loans (
    loan_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES raw.customers(customer_id),
    loan_amount NUMERIC(15,2) NOT NULL CHECK (loan_amount > 0),
    interest_rate NUMERIC(8,5) NOT NULL,
    term_months INTEGER NOT NULL CHECK (term_months > 0),
    origination_date DATE NOT NULL,
    loan_type VARCHAR(50) NOT NULL,
    outstanding_balance NUMERIC(15,2) NOT NULL CHECK (outstanding_balance >= 0)
);

CREATE TABLE IF NOT EXISTS raw.payments (
    payment_id BIGINT PRIMARY KEY,
    loan_id BIGINT NOT NULL REFERENCES raw.loans(loan_id),
    payment_date DATE NOT NULL,
    amount_due NUMERIC(15,2) NOT NULL CHECK (amount_due >= 0),
    amount_paid NUMERIC(15,2) NOT NULL CHECK (amount_paid >= 0),
    days_past_due INTEGER NOT NULL CHECK (days_past_due >= 0)
);

CREATE TABLE IF NOT EXISTS raw.defaults (
    loan_id BIGINT PRIMARY KEY REFERENCES raw.loans(loan_id),
    default_date DATE,
    default_flag BOOLEAN NOT NULL
);
