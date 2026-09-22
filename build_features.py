from __future__ import annotations

from sqlalchemy import text
from src.common import engine

FEATURE_SQL = r"""
DROP TABLE IF EXISTS analytics.loan_features;

CREATE TABLE analytics.loan_features AS
WITH payment_metrics AS (
    SELECT
        loan_id,
        MAX(days_past_due) FILTER (WHERE payment_date <= DATE '2026-02-28') AS max_dpd_obs_6m,
        AVG(CASE WHEN amount_due > 0 THEN amount_paid / amount_due END)
            FILTER (WHERE payment_date <= DATE '2026-02-28') AS avg_payment_ratio_obs_6m,
        COUNT(*) FILTER (
            WHERE payment_date <= DATE '2026-02-28' AND amount_paid < amount_due * 0.99
        ) AS missed_payments_obs_6m,
        COUNT(*) FILTER (
            WHERE payment_date <= DATE '2026-02-28' AND days_past_due >= 30
        ) AS payments_30plus_dpd_obs_6m
    FROM raw.payments
    GROUP BY loan_id
),
latest_payment AS (
    SELECT DISTINCT ON (loan_id)
        loan_id,
        days_past_due AS current_dpd,
        payment_date AS latest_payment_date
    FROM raw.payments
    ORDER BY loan_id, payment_date DESC
)
SELECT
    l.loan_id,
    l.customer_id,
    c.annual_income::double precision AS annual_income,
    c.credit_score::double precision AS credit_score,
    l.loan_amount::double precision AS loan_amount,
    l.interest_rate::double precision AS interest_rate,
    l.term_months::double precision AS term_months,
    l.outstanding_balance::double precision AS outstanding_balance,
    (l.loan_amount / NULLIF(c.annual_income, 0))::double precision AS loan_to_income,
    COALESCE(pm.max_dpd_obs_6m, 0)::double precision AS max_dpd_obs_6m,
    COALESCE(pm.avg_payment_ratio_obs_6m, 1)::double precision AS avg_payment_ratio_obs_6m,
    COALESCE(pm.missed_payments_obs_6m, 0)::double precision AS missed_payments_obs_6m,
    COALESCE(pm.payments_30plus_dpd_obs_6m, 0)::double precision AS payments_30plus_dpd_obs_6m,
    COALESCE(lp.current_dpd, 0)::double precision AS current_dpd,
    lp.latest_payment_date,
    d.default_flag::integer AS default_flag,
    l.loan_type,
    c.region
FROM raw.loans l
JOIN raw.customers c USING (customer_id)
JOIN raw.defaults d USING (loan_id)
LEFT JOIN payment_metrics pm USING (loan_id)
LEFT JOIN latest_payment lp USING (loan_id);

CREATE INDEX IF NOT EXISTS idx_loan_features_default ON analytics.loan_features(default_flag);
"""


def main() -> None:
    eng = engine()
    with eng.begin() as conn:
        for statement in [s.strip() for s in FEATURE_SQL.split(";") if s.strip()]:
            conn.execute(text(statement))
        n = conn.execute(text("SELECT COUNT(*) FROM analytics.loan_features")).scalar_one()
    print(f"built analytics.loan_features: {n:,} rows")


if __name__ == "__main__":
    main()
