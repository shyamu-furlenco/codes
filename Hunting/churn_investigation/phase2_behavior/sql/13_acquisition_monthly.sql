-- Monthly acquisition series (delivered_revenue_base_query), canonical documented patterns:
--   new customers   = COUNT(DISTINCT fur_id) WHERE activation_date = acquisition_date
--   delivered orders = COUNT(DISTINCT order_id), NOT filtered by acquisition_type (by design)
--   month dimension = DATE_TRUNC('month', activation_date)  (never start_date / acquisition_date)
-- Window starts 2024-01 (six months before the churn window) so the 6-month-lagged
-- ratio in §9 has a denominator for Jul-2024 → Jun-2026 churn months.
-- Feeds charts/06_acquisition_vs_churn.png. taxable_amount is first-cycle (delivery)
-- revenue only — the revenue column here is delivery-cycle economics, not MRR.
SELECT
  DATE_TRUNC('month', activation_date) AS month,
  COUNT(DISTINCT CASE WHEN activation_date = acquisition_date THEN fur_id END) AS new_customers,
  COUNT(DISTINCT order_id) AS delivered_orders,
  ROUND(SUM(taxable_amount), 0) AS delivered_revenue
FROM furlenco_gold.analytics.delivered_revenue_base_query
WHERE activation_date >= '2024-01-01' AND activation_date < '2026-07-01'
GROUP BY DATE_TRUNC('month', activation_date)
ORDER BY month;

-- Monthly delivered items (and attachments) — item-grain "in-flow" to compare against
-- churned items. Derived metric, not a documented pattern of this table: because
-- ITEM/ATTACHMENT rows carry only the earliest recognition cycle per entity, each
-- entity appears in exactly one activation month (verified: monthly sums equal the
-- window-wide distinct count, 1,103,305).
SELECT
  DATE_TRUNC('month', activation_date) AS month,
  COUNT(DISTINCT CASE WHEN accountable_entity_type = 'ITEM' THEN accountable_entity_id END) AS delivered_items,
  COUNT(DISTINCT CASE WHEN accountable_entity_type = 'ATTACHMENT' THEN accountable_entity_id END) AS delivered_attachments
FROM furlenco_gold.analytics.delivered_revenue_base_query
WHERE activation_date >= '2024-07-01' AND activation_date < '2026-07-01'
GROUP BY DATE_TRUNC('month', activation_date)
ORDER BY month;
