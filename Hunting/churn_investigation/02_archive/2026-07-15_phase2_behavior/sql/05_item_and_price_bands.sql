-- Query A: per-item_name churn profile, minimum-volume cutoff 1,000 churned items in window;
-- smaller names collapse into '(long tail < 1000)'. n_names counts distinct names per group.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT item_name, total_taxable_amount_value, TRY_CAST(base_price AS DOUBLE) AS bp,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
),
per_item AS (
  SELECT d.item_name,
         COUNT(*) AS items,
         MEDIAN(d.tenure_days) AS median_tenure_days,
         ROUND(AVG(CASE WHEN d.tenure_days <= 90 THEN 1.0 ELSE 0.0 END), 4) AS fast_churn_share_90d,
         ROUND(SUM(d.total_taxable_amount_value), 0) AS revenue_lost,
         ROUND(AVG(d.bp), 0) AS avg_base_price
  FROM d
  GROUP BY d.item_name
)
SELECT
  CASE WHEN per_item.items >= 1000 THEN per_item.item_name ELSE '(long tail < 1000)' END AS name_grp,
  COUNT(*) AS n_names,
  SUM(per_item.items) AS items,
  ROUND(AVG(per_item.median_tenure_days), 0) AS median_tenure_days,
  ROUND(SUM(per_item.items * per_item.fast_churn_share_90d) / SUM(per_item.items), 4) AS fast_churn_share_90d,
  SUM(per_item.revenue_lost) AS revenue_lost,
  ROUND(SUM(per_item.items * COALESCE(per_item.avg_base_price, 0)) / SUM(per_item.items), 0) AS avg_base_price
FROM per_item
GROUP BY name_grp
ORDER BY revenue_lost DESC;

-- Query B: price-band cut on TRY_CAST(base_price AS DOUBLE), by Transaction_type.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, total_taxable_amount_value,
         TRY_CAST(base_price AS DOUBLE) AS bp,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  d.Transaction_type,
  CASE WHEN d.bp IS NULL THEN 'unknown'
       WHEN d.bp < 500 THEN 'a. <500'
       WHEN d.bp < 1000 THEN 'b. 500-999'
       WHEN d.bp < 2000 THEN 'c. 1000-1999'
       WHEN d.bp < 5000 THEN 'd. 2000-4999'
       ELSE 'e. 5000+' END AS price_band,
  COUNT(*) AS items,
  MEDIAN(d.tenure_days) AS median_tenure_days,
  ROUND(AVG(CASE WHEN d.tenure_days <= 90 THEN 1.0 ELSE 0.0 END), 4) AS fast_churn_share_90d,
  ROUND(SUM(d.total_taxable_amount_value), 0) AS revenue_lost,
  ROUND(AVG(d.total_taxable_amount_value), 0) AS avg_revenue
FROM d
GROUP BY d.Transaction_type, price_band
ORDER BY d.Transaction_type, price_band;
