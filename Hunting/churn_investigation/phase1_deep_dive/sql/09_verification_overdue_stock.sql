-- Phase 2 verification queries (run 2026-07-13, both confirmed the Phase 1 claims).

-- ============================================
-- V1. Live RENEWAL_OVERDUE stock by days-past-charged_till_date bucket,
--     with notional monthly rent (basePrice, item-only — understates true MRR)
--     and the autopay-enabled slice (broken mandates).
-- ============================================
WITH overdue AS (
  SELECT
    i.id,
    DATEDIFF(day, i.charged_till_date, CURRENT_DATE()) AS days_overdue,
    CAST(COALESCE(NULLIF(i.pricing_details:basePrice::STRING, ''), '0') AS DOUBLE) AS base_price,
    i.is_autopay_enabled
  FROM furlenco_silver.order_management_systems_evolve.items AS i
  WHERE i.vertical = 'FURLENCO_RENTAL'
    AND i.state = 'RENEWAL_OVERDUE'
    AND i.charged_till_date IS NOT NULL
)
SELECT
  CASE
    WHEN days_overdue <= 0 THEN 'a_not_yet_due'
    WHEN days_overdue <= 30 THEN 'b_1_30d'
    WHEN days_overdue <= 90 THEN 'c_31_90d'
    WHEN days_overdue <= 365 THEN 'd_91_365d'
    ELSE 'e_over_1yr'
  END AS overdue_bucket,
  COUNT(1) AS items,
  CAST(ROUND(SUM(base_price) / 1e5, 1) AS DOUBLE) AS notional_mrr_lakh,
  COUNT(CASE WHEN is_autopay_enabled = 'true' THEN 1 END) AS autopay_items,
  CAST(ROUND(SUM(CASE WHEN is_autopay_enabled = 'true' THEN base_price ELSE 0 END) / 1e5, 1) AS DOUBLE) AS autopay_mrr_lakh
FROM overdue
GROUP BY 1
ORDER BY 1
;

-- ============================================
-- V2. Mar-2026 collections break: monthly share of churned items picked up
--     AFTER their paid period ended, and unpaid revenue at churn.
-- ============================================
SELECT
  CAST(revenue_loss_month AS STRING) AS loss_month,
  COUNT(DISTINCT item_ids) AS churned_items,
  COUNT(DISTINCT CASE WHEN post_ctd_pickup_days > 0 THEN item_ids END) AS post_ctd_items,
  CAST(ROUND(100.0 * COUNT(DISTINCT CASE WHEN post_ctd_pickup_days > 0 THEN item_ids END) / COUNT(DISTINCT item_ids), 1) AS DOUBLE) AS post_ctd_pct,
  CAST(ROUND(SUM(CASE WHEN post_ctd_pickup_days > 0 THEN post_ctd_pickup_days * per_day_revenue ELSE 0 END) / 1e5, 1) AS DOUBLE) AS unpaid_at_churn_lakh
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1
  AND revenue_loss_month >= '2025-07-01'
  AND revenue_loss_month < '2026-07-01'
GROUP BY 1
ORDER BY 1
;
