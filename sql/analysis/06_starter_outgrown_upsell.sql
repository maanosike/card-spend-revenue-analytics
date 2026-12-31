-- Q6: Pricing: Starter accounts that have outgrown the plan (avg card spend > EUR 10k/month in 2026)
-- Moving them to Pro: +EUR 150/month subscription, but their FX fee drops from 2.0% to 1.0%.
WITH usage AS (
    SELECT company_id,
           AVG(card_spend_eur)                                        AS avg_monthly_spend_eur,
           AVG(fx_fee_eur) / 0.020                                    AS avg_monthly_fx_volume_eur,
           AVG(total_revenue_eur)                                     AS current_monthly_revenue_eur
    FROM v_company_month
    WHERE month >= '2026-01' AND plan = 'Starter'
    GROUP BY company_id
)
SELECT c.company_id, c.company_name, c.industry, c.size_band,
       ROUND(u.avg_monthly_spend_eur)                                  AS avg_monthly_spend_eur,
       ROUND(u.current_monthly_revenue_eur, 1)                         AS revenue_on_starter_eur,
       ROUND(u.current_monthly_revenue_eur + 150 - 0.010 * u.avg_monthly_fx_volume_eur, 1) AS revenue_on_pro_eur,
       ROUND(150 - 0.010 * u.avg_monthly_fx_volume_eur, 1)             AS monthly_revenue_change_eur
FROM usage u
JOIN companies c USING (company_id)
WHERE c.status = 'Active' AND u.avg_monthly_spend_eur > 10000
ORDER BY u.avg_monthly_spend_eur DESC;
