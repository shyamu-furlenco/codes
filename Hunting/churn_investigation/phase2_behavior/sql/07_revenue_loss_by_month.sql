-- Revenue-loss timing: MRR lost bucketed by revenue_loss_month (when revenue actually
-- stops, per pipeline rule), split late vs on-time pickup. Note edge effects: the first
-- and last loss months are incomplete because the cohort is bounded by pickup date.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
)
SELECT
  base.revenue_loss_month,
  base.Transaction_type,
  CASE WHEN base.post_ctd_pickup_days > 0 THEN 'late_pickup' ELSE 'on_time' END AS pickup_timing,
  COUNT(*) AS items,
  ROUND(SUM(base.total_taxable_amount_value), 0) AS revenue_lost,
  ROUND(AVG(base.total_taxable_amount_value), 0) AS avg_revenue_per_item,
  ROUND(AVG(CASE WHEN base.post_ctd_pickup_days > 0 THEN base.post_ctd_pickup_days END), 1) AS avg_late_days
FROM base
GROUP BY base.revenue_loss_month, base.Transaction_type, pickup_timing
ORDER BY base.revenue_loss_month, base.Transaction_type, pickup_timing;
