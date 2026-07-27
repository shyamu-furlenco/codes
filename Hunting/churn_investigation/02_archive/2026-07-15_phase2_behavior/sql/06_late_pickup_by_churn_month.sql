-- Late-pickup (post_ctd_pickup_days > 0) share and revenue by churn (pickup) month.
-- Feeds charts/04_late_pickup_share.png. Shows the Mar-2026 step change in returns.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
)
SELECT
  DATE_TRUNC('month', CAST(base.pickup_date AS DATE)) AS churn_month,
  base.Transaction_type,
  COUNT(*) AS items,
  SUM(CASE WHEN base.post_ctd_pickup_days > 0 THEN 1 ELSE 0 END) AS late_items,
  ROUND(AVG(CASE WHEN base.post_ctd_pickup_days > 0 THEN 1.0 ELSE 0.0 END), 4) AS late_share,
  ROUND(SUM(CASE WHEN base.post_ctd_pickup_days > 0 THEN base.total_taxable_amount_value ELSE 0 END), 0) AS late_revenue,
  ROUND(AVG(CASE WHEN base.post_ctd_pickup_days > 0 THEN base.post_ctd_pickup_days END), 1) AS avg_late_days
FROM base
GROUP BY churn_month, base.Transaction_type
ORDER BY churn_month, base.Transaction_type;
