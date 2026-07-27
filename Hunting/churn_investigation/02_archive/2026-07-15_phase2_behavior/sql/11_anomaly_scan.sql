-- Anomaly scan behind ANOMALIES.md (run 2026-07-14). All on the deduped window:
-- pickup >= 2024-07-01 AND < 2026-07-01, rnk = 1, one row per item_ids.

-- A. Residual rnk=1 duplicates: what do they conflict on, and does row choice matter?
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
),
dup AS (
  SELECT item_ids, COUNT(*) AS n_rows,
         COUNT(DISTINCT pickup_date) AS n_pickup,
         COUNT(DISTINCT churn_flag) AS n_flag,
         COUNT(DISTINCT Transaction_type) AS n_type,
         COUNT(DISTINCT total_taxable_amount_value) AS n_rev,
         MAX(total_taxable_amount_value) - MIN(total_taxable_amount_value) AS rev_spread
  FROM base GROUP BY item_ids HAVING COUNT(*) > 1
)
SELECT COUNT(*) AS dup_item_ids, SUM(dup.n_rows) AS dup_rows,
       SUM(CASE WHEN dup.n_pickup > 1 THEN 1 ELSE 0 END) AS items_conflicting_pickup_date,
       SUM(CASE WHEN dup.n_flag > 1 THEN 1 ELSE 0 END) AS items_conflicting_churn_flag,
       SUM(CASE WHEN dup.n_type > 1 THEN 1 ELSE 0 END) AS items_conflicting_txn_type,
       SUM(CASE WHEN dup.n_rev > 1 THEN 1 ELSE 0 END) AS items_conflicting_revenue,
       ROUND(SUM(dup.rev_spread), 0) AS total_revenue_spread,
       ROUND(MAX(dup.rev_spread), 0) AS max_revenue_spread
FROM dup;

-- B. Validate tenure_in_months against the span implied by tenure_start/end.
--    For 1-month items the span is the rolling 30-day cycle (median 30d) -> the
--    "pickup near tenure_end_date" stat is near-tautological for MTM items.
WITH churn AS (
  SELECT item_ids, DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND activation_date IS NOT NULL AND Transaction_type = 'return_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_in_months, tenure_start_date, tenure_end_date
  FROM furlenco_silver.order_management_systems_evolve.items
  WHERE tenure_in_months IN (1, 3, 6, 12)
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT itm.tenure_in_months AS contract_months, COUNT(*) AS items,
       MEDIAN(DATEDIFF(itm.tenure_end_date, itm.tenure_start_date)) AS median_span_days,
       MEDIAN(churn.tenure_days) AS median_tenure_days,
       ROUND(AVG(CASE WHEN DATEDIFF(itm.tenure_end_date, itm.tenure_start_date) <= 35 THEN 1.0 ELSE 0.0 END), 4) AS span_le_1mo_share
FROM churn JOIN itm ON churn.item_ids = itm.id
GROUP BY contract_months ORDER BY contract_months;

-- C. Instant churns (tenure <= 14d) by contract term and return state.
WITH churn AS (
  SELECT item_ids, return_item_state,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND activation_date IS NOT NULL AND Transaction_type = 'return_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_in_months FROM furlenco_silver.order_management_systems_evolve.items
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT COALESCE(itm.tenure_in_months, -1) AS contract_months, churn.return_item_state,
       COUNT(*) AS items, MEDIAN(churn.tenure_days) AS median_tenure_days
FROM churn JOIN itm ON churn.item_ids = itm.id
WHERE churn.tenure_days <= 14
GROUP BY contract_months, churn.return_item_state ORDER BY items DESC;

-- D. post_ctd_pickup_days: extremes + internal consistency vs charged_till_date_from_item.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
)
SELECT MIN(base.post_ctd_pickup_days) AS min_days,
       PERCENTILE(base.post_ctd_pickup_days, 0.01) AS p01,
       PERCENTILE(base.post_ctd_pickup_days, 0.25) AS p25,
       MEDIAN(base.post_ctd_pickup_days) AS median,
       PERCENTILE(base.post_ctd_pickup_days, 0.95) AS p95,
       PERCENTILE(base.post_ctd_pickup_days, 0.99) AS p99,
       MAX(base.post_ctd_pickup_days) AS max_days,
       COUNT(CASE WHEN base.post_ctd_pickup_days > 30 THEN 1 END) AS late_gt_30d,
       COUNT(CASE WHEN base.post_ctd_pickup_days > 90 THEN 1 END) AS late_gt_90d,
       COUNT(CASE WHEN base.post_ctd_pickup_days < -180 THEN 1 END) AS early_lt_minus180,
       COUNT(CASE WHEN base.post_ctd_pickup_days <> DATEDIFF(CAST(base.pickup_date AS DATE), base.charged_till_date_from_item) THEN 1 END) AS post_ctd_mismatch_vs_ctd_col
FROM base;

-- D2. Mismatch anatomy by transaction type; late_flag_flips = rows whose on-time/late
--     classification depends on the definition chosen.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
m AS (
  SELECT Transaction_type, post_ctd_pickup_days,
         DATEDIFF(CAST(pickup_date AS DATE), charged_till_date_from_item) AS alt_days
  FROM base
)
SELECT m.Transaction_type, COUNT(*) AS items,
       COUNT(CASE WHEN m.post_ctd_pickup_days <> m.alt_days THEN 1 END) AS mismatch_rows,
       MEDIAN(CASE WHEN m.post_ctd_pickup_days <> m.alt_days THEN m.post_ctd_pickup_days - m.alt_days END) AS median_diff_when_mismatch,
       COUNT(CASE WHEN (m.post_ctd_pickup_days > 0) <> (m.alt_days > 0) THEN 1 END) AS late_flag_flips
FROM m GROUP BY m.Transaction_type;

-- H. Mar-26 late-pickup break decomposed by lateness duration (returns).
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2025-10-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND Transaction_type = 'return_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
)
SELECT DATE_TRUNC('month', CAST(base.pickup_date AS DATE)) AS churn_month, COUNT(*) AS items,
       COUNT(CASE WHEN base.post_ctd_pickup_days IN (1, 2) THEN 1 END) AS late_1_2d,
       COUNT(CASE WHEN base.post_ctd_pickup_days BETWEEN 3 AND 4 THEN 1 END) AS late_3_4d,
       COUNT(CASE WHEN base.post_ctd_pickup_days BETWEEN 5 AND 7 THEN 1 END) AS late_5_7d,
       COUNT(CASE WHEN base.post_ctd_pickup_days BETWEEN 8 AND 14 THEN 1 END) AS late_8_14d,
       COUNT(CASE WHEN base.post_ctd_pickup_days BETWEEN 15 AND 30 THEN 1 END) AS late_15_30d,
       COUNT(CASE WHEN base.post_ctd_pickup_days > 30 THEN 1 END) AS late_gt_30d
FROM base GROUP BY churn_month ORDER BY churn_month;

-- E+F+G. Revenue additivity, event->pickup ordering/lag, ancient tenures vs migration.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type, is_migrated_for_evolve, total_taxable_amount_value,
         taxable_amount, attachment_taxable_amount, item_taxableamount_vas, attachment_taxableamount_vas,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(payment_date AS DATE)) AS event_to_pickup_days
  FROM base
)
SELECT
  COUNT(CASE WHEN ABS(d.total_taxable_amount_value
                      - (COALESCE(d.taxable_amount, 0) + COALESCE(d.attachment_taxable_amount, 0)
                         + COALESCE(d.item_taxableamount_vas, 0) + COALESCE(d.attachment_taxableamount_vas, 0))) > 1
        THEN 1 END) AS additivity_violations_gt_1rupee,
  COUNT(CASE WHEN d.Transaction_type = 'return_item' AND d.event_to_pickup_days < 0 THEN 1 END) AS returns_pickup_before_event,
  MEDIAN(CASE WHEN d.Transaction_type = 'return_item' THEN d.event_to_pickup_days END) AS returns_median_event_to_pickup_days,
  PERCENTILE(CASE WHEN d.Transaction_type = 'return_item' THEN d.event_to_pickup_days END, 0.90) AS returns_p90_event_to_pickup_days,
  COUNT(CASE WHEN d.tenure_days > 1825 THEN 1 END) AS tenure_gt_5y,
  COUNT(CASE WHEN d.tenure_days > 1825 AND d.is_migrated_for_evolve = 'true' THEN 1 END) AS gt5y_and_migrated,
  ROUND(AVG(CASE WHEN d.is_migrated_for_evolve = 'true' THEN 1.0 ELSE 0.0 END), 4) AS migrated_share_overall
FROM d;
