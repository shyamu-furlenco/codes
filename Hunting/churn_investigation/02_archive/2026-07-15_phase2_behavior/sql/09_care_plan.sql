-- Care Plan (VAS) correlation: items with a Care Plan add-on (tenures or
-- vas_item_end_date populated) vs without, by Transaction_type.
-- Correlation only — attach rates differ by product/cohort, so not causal.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, churn_flag, total_taxable_amount_value, post_ctd_pickup_days,
         CASE WHEN tenures IS NOT NULL OR vas_item_end_date IS NOT NULL THEN 'has_care_plan' ELSE 'no_care_plan' END AS care_plan,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  d.care_plan,
  d.Transaction_type,
  COUNT(*) AS items,
  MEDIAN(d.tenure_days) AS median_tenure_days,
  ROUND(AVG(d.tenure_days), 1) AS mean_tenure_days,
  ROUND(AVG(CASE WHEN d.tenure_days <= 90 THEN 1.0 ELSE 0.0 END), 4) AS fast_churn_share_90d,
  ROUND(AVG(d.total_taxable_amount_value), 0) AS avg_revenue,
  ROUND(SUM(d.total_taxable_amount_value), 0) AS total_revenue,
  ROUND(AVG(CASE WHEN d.churn_flag = 'FULL' THEN 1.0 ELSE 0.0 END), 4) AS full_churn_share,
  ROUND(AVG(CASE WHEN d.post_ctd_pickup_days > 0 THEN 1.0 ELSE 0.0 END), 4) AS late_pickup_share
FROM d
GROUP BY d.care_plan, d.Transaction_type
ORDER BY d.care_plan, d.Transaction_type;
