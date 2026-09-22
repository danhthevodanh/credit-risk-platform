\echo '--- Portfolio exposure ---'
SELECT
    COUNT(*) AS loans,
    ROUND(SUM(outstanding_balance), 2) AS exposure,
    ROUND(AVG(loan_amount), 2) AS avg_original_loan
FROM raw.loans;

\echo '--- Exposure by loan type ---'
SELECT
    loan_type,
    COUNT(*) AS loans,
    ROUND(SUM(outstanding_balance), 2) AS exposure
FROM raw.loans
GROUP BY loan_type
ORDER BY exposure DESC;

\echo '--- Delinquency ---'
WITH latest AS (
    SELECT DISTINCT ON (loan_id)
        loan_id, days_past_due
    FROM raw.payments
    ORDER BY loan_id, payment_date DESC
)
SELECT
    COUNT(*) FILTER (WHERE days_past_due >= 30)::numeric / COUNT(*) AS pct_30plus,
    COUNT(*) FILTER (WHERE days_past_due >= 90)::numeric / COUNT(*) AS pct_90plus
FROM latest;

\echo '--- Default rate by credit-score band ---'
SELECT
    CASE
        WHEN c.credit_score >= 750 THEN '750+'
        WHEN c.credit_score >= 700 THEN '700-749'
        WHEN c.credit_score >= 650 THEN '650-699'
        WHEN c.credit_score >= 600 THEN '600-649'
        ELSE '<600'
    END AS score_band,
    COUNT(*) AS loans,
    ROUND(AVG(d.default_flag::int)::numeric, 4) AS default_rate
FROM raw.loans l
JOIN raw.customers c USING (customer_id)
JOIN raw.defaults d USING (loan_id)
GROUP BY score_band
ORDER BY MIN(c.credit_score) DESC;
