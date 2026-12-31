-- Q7: Risk: decline and fraud rates by category and currency
SELECT mc.merchant_category,
       CASE WHEN t.is_foreign_currency = 1 THEN 'Foreign' ELSE 'EUR' END AS currency,
       COUNT(*)                                          AS transactions,
       ROUND(100.0 * AVG(t.status = 'Declined'), 2)      AS decline_rate_pct,
       SUM(t.is_fraud)                                   AS fraud_cases,
       ROUND(10000.0 * AVG(t.is_fraud), 1)               AS fraud_per_10k_txns,
       ROUND(SUM(CASE WHEN t.is_fraud = 1 THEN t.amount_eur ELSE 0 END)) AS fraud_loss_eur
FROM transactions t
JOIN merchant_categories mc USING (category_id)
GROUP BY mc.merchant_category, currency
ORDER BY fraud_per_10k_txns DESC;
