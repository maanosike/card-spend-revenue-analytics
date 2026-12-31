-- Q4: Quarterly signup cohorts: share of customers still active N months after signup
-- (2025+ cohorts only: the data window starts Jan 2025, so earlier cohorts are survivors by definition)
WITH cohort AS (
    SELECT company_id,
           substr(signup_date, 1, 4) || '-Q' || ((CAST(substr(signup_date, 6, 2) AS INTEGER) + 2) / 3) AS cohort,
           signup_date,
           COALESCE(churn_date, '2026-12-31') AS end_date
    FROM companies
),
offsets(n) AS (VALUES (3), (6), (9), (12), (18))
SELECT c.cohort,
       COUNT(DISTINCT c.company_id) AS cohort_size,
       o.n                          AS months_after_signup,
       ROUND(1.0 * SUM(CASE WHEN date(c.signup_date, '+' || o.n || ' months') <= c.end_date THEN 1 ELSE 0 END)
             / COUNT(*), 3)         AS retention_rate
FROM cohort c
CROSS JOIN offsets o
WHERE c.signup_date >= '2025-01-01'
  AND date(c.signup_date, '+' || o.n || ' months') <= '2026-12-31'   -- only cohorts old enough to measure
GROUP BY c.cohort, o.n
ORDER BY c.cohort, o.n;
