-- Time-to-churn (activation_date → pickup_date, days): mean / p25 / median / p75 / p90
-- by Transaction_type × churn_flag, with grouping-set rollups. Excludes 9 null-activation rows.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, churn_flag,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
  WHERE activation_date IS NOT NULL
)
SELECT
  COALESCE(d.Transaction_type, 'ALL') AS txn_type,
  COALESCE(d.churn_flag, 'ALL') AS flag,
  COUNT(*) AS items,
  ROUND(AVG(d.tenure_days), 1) AS mean_days,
  PERCENTILE(d.tenure_days, 0.25) AS p25_days,
  MEDIAN(d.tenure_days) AS median_days,
  PERCENTILE(d.tenure_days, 0.75) AS p75_days,
  PERCENTILE(d.tenure_days, 0.90) AS p90_days
FROM d
GROUP BY GROUPING SETS ((d.Transaction_type, d.churn_flag), (d.Transaction_type), (d.churn_flag), ())
ORDER BY txn_type, flag;
