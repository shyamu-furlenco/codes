-- Monthly churn at customer grain (plus deduped item counts), for the §9
-- acquisition-vs-churn comparison. Same spine as the rest of the report:
-- rnk = 1, deduped to one row per item_ids.
--   churning_customers   = distinct users with any churn event in the month
--   full_churn_customers = distinct users whose churn that month was FULL
--     (a user can appear in two different months — each FULL churn is an event)
-- Feeds charts/06_acquisition_vs_churn.png and 07_items_in_vs_out.png.
WITH base AS (
  SELECT user_ids, item_ids, churn_flag, pickup_date
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
)
SELECT
  DATE_TRUNC('month', CAST(pickup_date AS DATE)) AS month,
  COUNT(*) AS churned_items,
  COUNT(DISTINCT user_ids) AS churning_customers,
  COUNT(DISTINCT CASE WHEN churn_flag = 'FULL' THEN user_ids END) AS full_churn_customers
FROM base
GROUP BY DATE_TRUNC('month', CAST(pickup_date AS DATE))
ORDER BY month;
