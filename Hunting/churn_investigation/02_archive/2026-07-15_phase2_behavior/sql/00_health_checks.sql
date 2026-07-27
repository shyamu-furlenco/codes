-- Health checks for the analysis window (pickup Jul-2024 → Jun-2026, rnk = 1).
-- Establishes: row count, dedup delta, null/negative anomalies, base_price castability.
-- Result (2026-07-14): 746,994 rnk1 rows → 744,415 deduped items; 9 null activation_date;
-- 0 negative tenure; 0 base_price cast failures; 0 null/negative revenue.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
),
flagged AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) AS rn
  FROM base
)
SELECT
  COUNT(*) AS rnk1_rows,
  COUNT(CASE WHEN rn = 1 THEN 1 END) AS deduped_items,
  COUNT(CASE WHEN rn = 1 AND activation_date IS NULL THEN 1 END) AS null_activation,
  COUNT(CASE WHEN rn = 1 AND DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) < 0 THEN 1 END) AS negative_tenure,
  COUNT(CASE WHEN rn = 1 AND base_price IS NOT NULL AND TRIM(base_price) <> '' AND TRY_CAST(base_price AS DOUBLE) IS NULL THEN 1 END) AS base_price_cast_fail,
  COUNT(CASE WHEN rn = 1 AND (base_price IS NULL OR TRIM(base_price) = '') THEN 1 END) AS base_price_blank,
  COUNT(CASE WHEN rn = 1 AND (churn_flag IS NULL OR churn_flag NOT IN ('FULL','PARTIAL')) THEN 1 END) AS odd_churn_flag,
  COUNT(CASE WHEN rn = 1 AND (Transaction_type IS NULL OR Transaction_type NOT IN ('return_item','rent_to_purchase_item')) THEN 1 END) AS odd_txn_type,
  COUNT(CASE WHEN rn = 1 AND total_taxable_amount_value IS NULL THEN 1 END) AS null_revenue,
  COUNT(CASE WHEN rn = 1 AND total_taxable_amount_value < 0 THEN 1 END) AS negative_revenue,
  COUNT(CASE WHEN rn = 1 AND revenue_loss_month IS NULL THEN 1 END) AS null_revenue_loss_month,
  COUNT(CASE WHEN rn = 1 AND post_ctd_pickup_days IS NULL THEN 1 END) AS null_post_ctd_days
FROM flagged;
