-- Health checks on the acquisition table (delivered_revenue_base_query).
-- Result (2026-07-14, refreshed_at 2026-07-14 12:44 IST — same refresh batch as the churn table):
--   2,364,039 rows; activation range 2013-05-30 → 2026-07-14; 364,054 distinct customers all-time;
--   16 null activation_date (0.0007%), 2 null taxable_amount, 0 negative taxable_amount, 0 null fur_id.
SELECT
  COUNT(*) AS total_rows,
  MIN(activation_date) AS min_activation, MAX(activation_date) AS max_activation,
  MIN(acquisition_date) AS min_acq, MAX(acquisition_date) AS max_acq,
  MAX(refreshed_at) AS refreshed_at,
  COUNT(CASE WHEN fur_id IS NULL OR TRIM(fur_id) = '' THEN 1 END) AS null_fur_id,
  COUNT(CASE WHEN activation_date IS NULL THEN 1 END) AS null_activation,
  COUNT(CASE WHEN acquisition_date IS NULL THEN 1 END) AS null_acquisition,
  COUNT(CASE WHEN taxable_amount IS NULL THEN 1 END) AS null_taxable,
  COUNT(CASE WHEN taxable_amount < 0 THEN 1 END) AS negative_taxable,
  COUNT(DISTINCT fur_id) AS distinct_customers_all_time
FROM furlenco_gold.analytics.delivered_revenue_base_query;

-- Window scalars (activation Jul-2024 → Jun-2026), used to reconcile the monthly series:
--   1,863,737 rows; 280,502 distinct new customers (vs 305,066 monthly event sum → 8.05% re-acquisitions);
--   401,009 distinct orders (vs 402,980 monthly sum → 0.49% orders spanning two activation months);
--   1,103,305 distinct delivered items (equals the monthly sum exactly — no cross-month duplication);
--   ₹51.2 Cr first-cycle delivered revenue.
SELECT
  COUNT(*) AS rows_window,
  COUNT(DISTINCT CASE WHEN activation_date = acquisition_date THEN fur_id END) AS distinct_new_customers,
  COUNT(DISTINCT fur_id) AS distinct_delivered_customers,
  COUNT(DISTINCT order_id) AS distinct_delivered_orders,
  COUNT(DISTINCT CASE WHEN accountable_entity_type = 'ITEM' THEN accountable_entity_id END) AS distinct_delivered_items,
  ROUND(SUM(taxable_amount), 0) AS total_delivered_revenue
FROM furlenco_gold.analytics.delivered_revenue_base_query
WHERE activation_date >= '2024-07-01' AND activation_date < '2026-07-01';
