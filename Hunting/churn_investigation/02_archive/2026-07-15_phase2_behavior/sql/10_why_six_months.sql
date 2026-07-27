-- WHY the "6-month modal churn": decomposition of the tenure distribution into
-- renewal-boundary spikes and contract-term populations. Joins the churn spine to
-- furlenco_silver.order_management_systems_evolve.items (key: item_ids = items.id,
-- 100% join coverage verified). Feeds charts/05_tenure_comb.png.

-- A. Weekly-bin histogram: reveals the comb of monthly spikes (peaks at weeks 12-13,
--    17, 21, 25-26, 51-52 = months 3, 4, 5, 6, 12).
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT Transaction_type,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
  WHERE activation_date IS NOT NULL
)
SELECT
  FLOOR(d.tenure_days / 7) AS week_bin,
  COUNT(CASE WHEN d.Transaction_type = 'return_item' THEN 1 END) AS return_items,
  COUNT(CASE WHEN d.Transaction_type = 'rent_to_purchase_item' THEN 1 END) AS tto_items
FROM d
WHERE d.tenure_days >= 0 AND d.tenure_days < 420
GROUP BY week_bin
ORDER BY week_bin;

-- B. Contract-term mix of churned items + share exiting at a multiple of their term.
--    Result: 72% of churned returns are 1-month (month-to-month); 6-mo contracts put
--    41% of their exits at exactly month 6; commitment mix drives the walls.
WITH churn AS (
  SELECT item_ids, Transaction_type,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1 AND activation_date IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_in_months
  FROM furlenco_silver.order_management_systems_evolve.items
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT
  churn.Transaction_type,
  COALESCE(itm.tenure_in_months, -1) AS contract_months,
  COUNT(*) AS items,
  MEDIAN(churn.tenure_days) AS median_tenure_days,
  ROUND(AVG(CASE WHEN itm.tenure_in_months > 0
                  AND CAST(ROUND(churn.tenure_days / 30.44) AS INT) >= 1
                  AND MOD(CAST(ROUND(churn.tenure_days / 30.44) AS INT), itm.tenure_in_months) = 0
             THEN 1.0 ELSE 0.0 END), 4) AS exit_at_contract_multiple_share
FROM churn
LEFT JOIN itm ON churn.item_ids = itm.id
GROUP BY churn.Transaction_type, contract_months
ORDER BY churn.Transaction_type, items DESC;

-- C. Exit-month histogram per contract term (3/6/12), returns only.
--    Result: 6-mo contracts spike at exit month 6 (41k of 103k); 12-mo at month 12;
--    3-mo contracts spike at months 4, 9 and 15 — NOT explained by pickup lag (median
--    5d, see sql/11 F); best fit is term + one monthly renewal / multi-term chaining
--    (open question, see ANOMALIES.md C3).
WITH churn AS (
  SELECT item_ids,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND activation_date IS NOT NULL AND Transaction_type = 'return_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_in_months
  FROM furlenco_silver.order_management_systems_evolve.items
  WHERE tenure_in_months IN (3, 6, 12)
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT
  itm.tenure_in_months AS contract_months,
  LEAST(CAST(ROUND(churn.tenure_days / 30.44) AS INT), 18) AS exit_month,
  COUNT(*) AS items
FROM churn
JOIN itm ON churn.item_ids = itm.id
GROUP BY contract_months, exit_month
ORDER BY contract_months, exit_month;

-- D. Pickup date vs items.tenure_end_date (current contract-cycle end):
--    51% of return pickups within +/-7d of cycle end (~25% uniform baseline).
--    CAUTION: for 1-month (MTM) items tenure_start->end IS the rolling 30-day cycle,
--    so proximity stats are weak evidence for them (ANOMALIES.md C2); the weekly comb
--    (query A) is the primary evidence for renewal-gate churn.
WITH churn AS (
  SELECT item_ids, Transaction_type, CAST(pickup_date AS DATE) AS pdate
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_end_date
  FROM furlenco_silver.order_management_systems_evolve.items
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT
  churn.Transaction_type,
  CASE WHEN itm.tenure_end_date IS NULL THEN 'no_match_or_null'
       WHEN DATEDIFF(churn.pdate, itm.tenure_end_date) < -30 THEN 'a. >30d before contract end'
       WHEN DATEDIFF(churn.pdate, itm.tenure_end_date) < -7 THEN 'b. 8-30d before'
       WHEN DATEDIFF(churn.pdate, itm.tenure_end_date) <= 7 THEN 'c. within +/-7d of contract end'
       WHEN DATEDIFF(churn.pdate, itm.tenure_end_date) <= 30 THEN 'd. 8-30d after'
       ELSE 'e. >30d after contract end' END AS pickup_vs_contract_end,
  COUNT(*) AS items
FROM churn
LEFT JOIN itm ON churn.item_ids = itm.id
GROUP BY churn.Transaction_type, pickup_vs_contract_end
ORDER BY churn.Transaction_type, pickup_vs_contract_end;

-- E. Composition of the three big spikes (3m / 6m / 12m windows) by contract term.
--    Result: 3m spike = 97% month-to-month; 6m spike = 57% 6-mo contract expiry
--    + 40% month-to-month; 12m spike = 37% 12-mo + 32% 1-mo + 22% 6-mo (2nd term).
WITH churn AS (
  SELECT item_ids,
         CASE WHEN DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) BETWEEN 84 AND 97 THEN 'spike_3m'
              WHEN DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) BETWEEN 175 AND 188 THEN 'spike_6m'
              WHEN DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) BETWEEN 357 AND 370 THEN 'spike_12m'
              ELSE 'off_spike' END AS spike
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND activation_date IS NOT NULL AND Transaction_type = 'return_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
itm AS (
  SELECT id, tenure_in_months
  FROM furlenco_silver.order_management_systems_evolve.items
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingestion_timestamp DESC) = 1
)
SELECT
  churn.spike,
  CASE WHEN itm.tenure_in_months IN (1, 3, 6, 12) THEN CAST(itm.tenure_in_months AS STRING) ELSE 'other' END AS contract_months,
  COUNT(*) AS items
FROM churn
JOIN itm ON churn.item_ids = itm.id
GROUP BY churn.spike, contract_months
ORDER BY churn.spike, contract_months;
