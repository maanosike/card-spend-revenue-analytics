-- Q2: Which segments are worth the most? Average revenue per account (ARPA) per month, 2026
SELECT plan,
       size_band,
       COUNT(DISTINCT company_id)                                   AS customers,
       ROUND(SUM(total_revenue_eur) / COUNT(*), 1)                  AS arpa_monthly_eur,
       ROUND(SUM(card_spend_eur) / COUNT(*))                        AS avg_monthly_spend_eur,
       ROUND(100.0 * SUM(subscription_eur) / SUM(total_revenue_eur), 1) AS pct_revenue_from_subscription
FROM v_company_month
WHERE month >= '2026-01'
GROUP BY plan, size_band
ORDER BY arpa_monthly_eur DESC;
