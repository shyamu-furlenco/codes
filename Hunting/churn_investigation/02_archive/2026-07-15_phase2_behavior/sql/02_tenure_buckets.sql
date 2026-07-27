-- Time-to-churn distribution buckets (0-30 / 31-90 / 91-180 / 181-365 / 365+ days)
-- by Transaction_type × churn_flag. 'unknown' bucket = null activation_date rows.
-- Feeds charts/01_time_to_churn_distribution.png.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, churn_flag, total_taxable_amount_value,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  d.Transaction_type,
  d.churn_flag,
  CASE WHEN d.tenure_days IS NULL THEN 'unknown'
       WHEN d.tenure_days <= 30 THEN '0-30d'
       WHEN d.tenure_days <= 90 THEN '31-90d'
       WHEN d.tenure_days <= 180 THEN '91-180d'
       WHEN d.tenure_days <= 365 THEN '181-365d'
       ELSE '365d+' END AS tenure_bucket,
  COUNT(*) AS items,
  ROUND(SUM(d.total_taxable_amount_value), 0) AS revenue_lost
FROM d
GROUP BY d.Transaction_type, d.churn_flag, tenure_bucket
ORDER BY d.Transaction_type, d.churn_flag, tenure_bucket;
