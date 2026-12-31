-- Q1: How is revenue growing, and which stream drives it?
SELECT month,
       COUNT(*)                         AS active_customers,
       ROUND(SUM(card_spend_eur))       AS card_spend_eur,
       ROUND(SUM(subscription_eur))     AS subscription_eur,
       ROUND(SUM(interchange_eur))      AS interchange_eur,
       ROUND(SUM(fx_fee_eur))           AS fx_fee_eur,
       ROUND(SUM(total_revenue_eur))    AS total_revenue_eur,
       ROUND(10000.0 * (SUM(interchange_eur) + SUM(fx_fee_eur)) / SUM(card_spend_eur), 1) AS take_rate_bps
FROM v_company_month
GROUP BY month
ORDER BY month;
