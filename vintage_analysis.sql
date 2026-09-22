WITH vintages AS (
    SELECT
        l.loan_id,
        date_trunc('month', l.origination_date)::date AS vintage_month,
        p.payment_date,
        p.days_past_due,
        ((date_part('year', age(p.payment_date, l.origination_date)) * 12)
          + date_part('month', age(p.payment_date, l.origination_date)))::int AS mob
    FROM raw.loans l
    JOIN raw.payments p USING (loan_id)
)
SELECT
    vintage_month,
    mob,
    COUNT(*) AS observations,
    ROUND(AVG((days_past_due >= 30)::int)::numeric, 4) AS rate_30plus
FROM vintages
WHERE mob BETWEEN 0 AND 24
GROUP BY vintage_month, mob
ORDER BY vintage_month, mob;
