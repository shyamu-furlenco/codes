-- Monthly churn trend by pickup month: volume, median tenure at churn, MRR lost,
-- by Transaction_type × churn_flag. Feeds charts/02_monthly_trend.png.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, churn_flag, total_taxable_amount_value,
         DATE_TRUNC('month', CAST(pickup_date AS DATE)) AS churn_month,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  d.churn_month,
  d.Transaction_type,
  d.churn_flag,
  COUNT(*) AS items,
  MEDIAN(d.tenure_days) AS median_tenure_days,
  ROUND(SUM(d.total_taxable_amount_value), 0) AS revenue_lost
FROM d
GROUP BY d.churn_month, d.Transaction_type, d.churn_flag
ORDER BY d.churn_month, d.Transaction_type, d.churn_flag;
