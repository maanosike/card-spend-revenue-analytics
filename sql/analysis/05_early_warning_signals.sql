-- Q5: Early-warning list: active customers whose last-3-month spend fell >30% vs the 3 months before
WITH m AS (
    SELECT company_id, month, card_spend_eur, total_revenue_eur,
           SUM(card_spend_eur) OVER w3                                   AS spend_last3,
           SUM(card_spend_eur) OVER (PARTITION BY company_id ORDER BY month
                                     ROWS BETWEEN 5 PRECEDING AND 3 PRECEDING) AS spend_prev3,
           ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY month DESC) AS rn
    FROM v_company_month
    WINDOW w3 AS (PARTITION BY company_id ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
)
SELECT c.company_id, c.company_name, c.plan, c.industry,
       ROUND(m.spend_prev3) AS spend_prev_3m,
       ROUND(m.spend_last3) AS spend_last_3m,
       ROUND(100.0 * (m.spend_last3 / m.spend_prev3 - 1), 1) AS spend_change_pct
FROM m
JOIN companies c USING (company_id)
WHERE m.rn = 1 AND c.status = 'Active' AND m.month = '2026-12'
  AND m.spend_prev3 > 0 AND m.spend_last3 < 0.7 * m.spend_prev3
ORDER BY m.spend_prev3 DESC
LIMIT 25;
