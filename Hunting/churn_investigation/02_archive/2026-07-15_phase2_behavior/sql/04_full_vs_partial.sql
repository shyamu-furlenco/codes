-- FULL vs PARTIAL churn side-by-side: volume, users, tenure, revenue, late-pickup behavior.
-- Feeds charts/03_full_vs_partial.png. Note: a user can appear under both FULL and
-- PARTIAL if they partial-churned earlier and fully churned later in the window.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT churn_flag, Transaction_type, user_ids, total_taxable_amount_value, post_ctd_pickup_days,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  COALESCE(d.churn_flag, 'ALL') AS flag,
  COALESCE(d.Transaction_type, 'ALL') AS txn_type,
  COUNT(*) AS items,
  COUNT(DISTINCT d.user_ids) AS users,
  MEDIAN(d.tenure_days) AS median_tenure_days,
  ROUND(AVG(d.total_taxable_amount_value), 0) AS avg_revenue,
  ROUND(SUM(d.total_taxable_amount_value), 0) AS total_revenue,
  ROUND(AVG(CASE WHEN d.post_ctd_pickup_days > 0 THEN 1.0 ELSE 0.0 END), 4) AS late_pickup_share,
  ROUND(AVG(CASE WHEN d.post_ctd_pickup_days > 0 THEN d.post_ctd_pickup_days END), 1) AS avg_late_days,
  MEDIAN(CASE WHEN d.post_ctd_pickup_days > 0 THEN d.post_ctd_pickup_days END) AS median_late_days
FROM d
GROUP BY GROUPING SETS ((d.churn_flag, d.Transaction_type), (d.churn_flag))
ORDER BY flag, txn_type;
