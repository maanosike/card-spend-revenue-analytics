-- Q3: Merchant category economics: where spend happens vs where revenue is earned
SELECT merchant_category,
       COUNT(*)                                                     AS transactions,
       ROUND(SUM(amount_eur))                                       AS spend_eur,
       ROUND(SUM(interchange_eur + fx_fee_eur))                     AS card_revenue_eur,
       ROUND(100.0 * SUM(amount_eur) / SUM(SUM(amount_eur)) OVER (), 1) AS pct_of_spend,
       ROUND(10000.0 * SUM(interchange_eur + fx_fee_eur) / SUM(amount_eur), 1) AS revenue_bps,
       ROUND(100.0 * AVG(is_foreign_currency), 1)                   AS pct_foreign_currency
FROM v_txn_revenue
GROUP BY merchant_category
ORDER BY card_revenue_eur DESC;
