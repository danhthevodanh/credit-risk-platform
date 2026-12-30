from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from faker import Faker

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 42
N_CUSTOMERS = 10_000
N_LOANS = 20_000
MONTHS = 12

rng = np.random.default_rng(SEED)
fake = Faker()
Faker.seed(SEED)


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def generate_customers() -> pd.DataFrame:
    customer_id = np.arange(1, N_CUSTOMERS + 1)
    ages = rng.integers(18, 76, N_CUSTOMERS)
    today = pd.Timestamp("2026-09-01")
    birth_dates = today - pd.to_timedelta(ages * 365.25, unit="D")

    employment = rng.choice(
        ["employed", "self_employed", "unemployed", "student"],
        size=N_CUSTOMERS,
        p=[0.67, 0.18, 0.10, 0.05],
    )
    employment_income_factor = pd.Series(employment).map(
        {"employed": 1.0, "self_employed": 1.15, "unemployed": 0.35, "student": 0.25}
    ).to_numpy()
    income = rng.lognormal(mean=10.65, sigma=0.55, size=N_CUSTOMERS) * employment_income_factor
    income = np.clip(income, 4_000, 250_000)

    score = rng.normal(670, 75, N_CUSTOMERS)
    score += np.where(employment == "unemployed", -55, 0)
    score += np.where(employment == "student", -25, 0)
    score = np.clip(score, 300, 850).astype(int)

    return pd.DataFrame(
        {
            "customer_id": customer_id,
            "birth_date": pd.to_datetime(birth_dates).date,
            "employment_status": employment,
            "annual_income": np.round(income, 2),
            "credit_score": score,
            "region": rng.choice(["north", "south", "central"], N_CUSTOMERS, p=[0.34, 0.43, 0.23]),
            "created_at": pd.Timestamp("2026-09-01 09:00:00"),
        }
    )


def generate_loans(customers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    loan_id = np.arange(1, N_LOANS + 1)
    sampled = customers.sample(N_LOANS, replace=True, random_state=SEED).reset_index(drop=True)
    loan_type = rng.choice(["personal", "auto", "mortgage", "credit_line"], N_LOANS, p=[0.44, 0.22, 0.12, 0.22])
    type_factor = pd.Series(loan_type).map({"personal": 0.35, "auto": 0.70, "mortgage": 2.60, "credit_line": 0.22}).to_numpy()
    noise = rng.lognormal(0, 0.35, N_LOANS)
    loan_amount = sampled["annual_income"].to_numpy() * type_factor * noise
    loan_amount = np.clip(loan_amount, 500, 350_000)

    lti = loan_amount / sampled["annual_income"].to_numpy()
    score = sampled["credit_score"].to_numpy()
    base_rate = 0.055 + np.maximum(700 - score, 0) / 5000 + np.maximum(lti - 0.5, 0) * 0.025
    interest = np.clip(base_rate + rng.normal(0, 0.012, N_LOANS), 0.025, 0.32)
    term = pd.Series(loan_type).map({"personal": 36, "auto": 60, "mortgage": 240, "credit_line": 24}).to_numpy()
    term = np.maximum(12, term + rng.choice([-12, 0, 12], N_LOANS, p=[0.2, 0.6, 0.2]))

    start = pd.Timestamp("2024-09-01")
    offsets = rng.integers(0, 24 * 30, N_LOANS)
    origination = start + pd.to_timedelta(offsets, unit="D")
    months_elapsed = np.minimum(((pd.Timestamp("2026-09-01") - origination).days / 30.44).astype(int), term)
    amort_fraction = np.clip(months_elapsed / term, 0, 0.95)
    outstanding = loan_amount * (1 - amort_fraction * rng.uniform(0.75, 1.0, N_LOANS))

    unemployment = (sampled["employment_status"].to_numpy() == "unemployed").astype(float)
    logit = -3.0 + (650 - score) / 80 + 0.95 * np.maximum(lti - 0.45, 0) + 0.9 * unemployment
    pd_true = np.clip(sigmoid(logit), 0.005, 0.75)
    default_flag = rng.random(N_LOANS) < pd_true

    default_month = np.where(default_flag, rng.integers(7, MONTHS + 1, N_LOANS), -1)
    default_date = [
        (pd.Timestamp("2025-08-01") + pd.offsets.MonthBegin(int(m))).date() if m > 0 else pd.NaT
        for m in default_month
    ]

    loans = pd.DataFrame(
        {
            "loan_id": loan_id,
            "customer_id": sampled["customer_id"].to_numpy(),
            "loan_amount": np.round(loan_amount, 2),
            "interest_rate": np.round(interest, 5),
            "term_months": term.astype(int),
            "origination_date": pd.to_datetime(origination).date,
            "loan_type": loan_type,
            "outstanding_balance": np.round(np.maximum(outstanding, 0), 2),
        }
    )
    defaults = pd.DataFrame(
        {"loan_id": loan_id, "default_date": default_date, "default_flag": default_flag}
    )
    defaults["_default_month"] = default_month
    return loans, defaults


def generate_payments(loans: pd.DataFrame, defaults: pd.DataFrame) -> pd.DataFrame:
    rows = []
    payment_id = 1
    default_map = defaults.set_index("loan_id")["_default_month"].to_dict()
    for row in loans.itertuples(index=False):
        due = max(20.0, row.loan_amount / row.term_months + row.loan_amount * row.interest_rate / 12)
        dmonth = int(default_map[row.loan_id])
        arrears = 0
        for month in range(1, MONTHS + 1):
            pay_date = pd.Timestamp("2025-08-01") + pd.offsets.MonthBegin(month)
            if dmonth > 0 and month >= dmonth:
                arrears += int(rng.integers(28, 36))
                paid_ratio = float(rng.choice([0.0, 0.15, 0.35], p=[0.65, 0.2, 0.15]))
            else:
                stress = max(0.0, (650 - (780 - row.interest_rate * 400)) / 300)
                late_prob = min(0.22, 0.05 + stress)
                if rng.random() < late_prob:
                    arrears = int(rng.choice([7, 15, 30, 45], p=[0.35, 0.3, 0.25, 0.1]))
                    paid_ratio = float(rng.uniform(0.55, 0.95))
                else:
                    arrears = 0
                    paid_ratio = float(rng.uniform(0.98, 1.02))
            amount_paid = min(due * paid_ratio, due)
            rows.append((payment_id, row.loan_id, pay_date.date(), round(due, 2), round(amount_paid, 2), arrears))
            payment_id += 1
    return pd.DataFrame(rows, columns=["payment_id", "loan_id", "payment_date", "amount_due", "amount_paid", "days_past_due"])


def validate(customers: pd.DataFrame, loans: pd.DataFrame, payments: pd.DataFrame) -> None:
    assert customers["customer_id"].is_unique
    assert loans["loan_id"].is_unique
    assert payments["payment_id"].is_unique
    assert customers["credit_score"].between(300, 850).all()
    assert (customers["annual_income"] > 0).all()
    assert (loans["loan_amount"] > 0).all()
    assert (payments[["amount_due", "amount_paid", "days_past_due"]] >= 0).all().all()


def main() -> None:
    customers = generate_customers()
    loans, defaults = generate_loans(customers)
    payments = generate_payments(loans, defaults)
    validate(customers, loans, payments)

    defaults = defaults.drop(columns=["_default_month"])
    customers.to_csv(OUT / "customers.csv", index=False)
    loans.to_csv(OUT / "loans.csv", index=False)
    payments.to_csv(OUT / "payments.csv", index=False)
    defaults.to_csv(OUT / "defaults.csv", index=False)

    print(f"customers: {len(customers):,}")
    print(f"loans: {len(loans):,}")
    print(f"payments: {len(payments):,}")
    print(f"defaults: {int(defaults['default_flag'].sum()):,} ({defaults['default_flag'].mean():.2%})")
    print(f"output: {OUT}")


if __name__ == "__main__":
    main()
