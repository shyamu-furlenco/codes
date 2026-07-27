-- Monthly churn trend: items churned, FULL/PARTIAL split, FULL-churn customers, MRR lost.
-- Source: furlenco_gold.analytics.rental_churn_query (churn spine; refreshed every 4h).
-- Grain: one row per month. Params: replace the two date literals to move the window.
-- Validated 2026-07-13: FULL + PARTIAL = total holds for all 24 months.
-- NOTE: always rnk = 1 and COUNT(DISTINCT item_ids) — the spine has ~0.3% row fan-out
-- from the attachment join (819,754 rows vs 817,013 distinct items at rnk = 1).

SELECT
  CAST(revenue_loss_month AS STRING) AS loss_month,
  COUNT(DISTINCT item_ids) AS churned_items,
  COUNT(DISTINCT CASE WHEN churn_flag = 'FULL' THEN item_ids END) AS full_items,
  COUNT(DISTINCT CASE WHEN churn_flag = 'PARTIAL' THEN item_ids END) AS partial_items,
  COUNT(DISTINCT CASE WHEN Transaction_type = 'rent_to_purchase_item' THEN item_ids END) AS tto_items,
  COUNT(DISTINCT CASE WHEN churn_flag = 'FULL' THEN user_ids END) AS full_churn_users,
  ROUND(SUM(total_taxable_amount_value) / 1e5, 1) AS mrr_lost_lakh
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1
  AND revenue_loss_month >= '2024-07-01'   -- :window_start
  AND revenue_loss_month < '2026-07-01'    -- :window_end
GROUP BY 1
ORDER BY 1
