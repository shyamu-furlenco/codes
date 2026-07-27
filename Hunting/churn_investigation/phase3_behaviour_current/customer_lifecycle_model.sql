-- =====================================================================================
-- Customer Subscription Lifecycle Model  (FURLENCO_RENTAL, per-subscription grain)
-- Purpose : retention / churn behavioural analysis. Join (activation) -> Leave.
-- Grain   : one row per subscription = one items.id.
-- Join    : items.activation_date (survives renewals; stable cohort anchor).
-- Leave   : RETURN / TTO from furlenco_gold.analytics.rental_churn_query (rnk=1),
--           SWAP_OUT from swap_items. RETAINED = still on rent (right-censored).
--           NOTE: TTO = "converted to ownership" (a buyout), counted as a leave for on-rent
--           status but it is NOT a lost customer — see the findings report's incl/excl-TTO note.
-- Churn   : churn_flag FULL (customer fully churned) / PARTIAL (has other active items),
--           authoritative from the gold churn engine (cross-system SMS+Furbooks).
-- Scope   : vertical='FURLENCO_RENTAL', exclude migrated, activated only, LAST 24 MONTHS.
--           >>> The 24-month filter is ACTIVE below so this reproduces the findings report
--           (~1.14M subs). REMOVE that one line for the full activated history (~1.43M).
-- Validated 2026-07-21 on live data; QA-verified 2026-07-21 (all headline numbers reproduce).
-- Catalogs: furlenco_silver (Silver), furlenco_gold (Gold). NOTE: NOT 'silver'/'gold'.
-- Materialise: CREATE TABLE `/Users/shyamu.yadav@furlenco.com/customer_subscription_lifecycle`
--              USING DELTA AS <SECTION A SELECT>   (run manually; MCP connector is read-only)
-- =====================================================================================

-- ============================ SECTION A: per-subscription model ========================
WITH scope_items AS (
  SELECT
    i.id                                    AS subscription_id,
    i.user_id,
    i.order_id,
    i.bundle_id,
    i.state                                 AS item_state,
    CAST(i.activation_date AS DATE)         AS activation_date,
    DATE_TRUNC('MONTH', i.activation_date)  AS cohort_month,
    i.tenure_in_months                      AS seg_plan_tenure_months,   -- 1 / 3 / 6 / 12 (1-mo ~77%)
    i.is_autopay_enabled                    AS seg_autopay,              -- 'true'/'false' (weak retention signal)
    TRY_CAST(CAST(i.current_pricing_details_baseprice AS STRING) AS DECIMAL(18,2)) AS monthly_base_price,
    TRY_CAST(CAST(i.current_pricing_details_strikeprice AS STRING) AS DECIMAL(18,2))
      - TRY_CAST(CAST(i.current_pricing_details_baseprice AS STRING) AS DECIMAL(18,2)) AS seg_discount_amount,
    i.snapshotted_delivery_address_id,
    i.catalog_item_id,           -- for product-category join (product_type_label is 100% NULL — unusable)
    i.product_group_id,          -- for product-category join
    i.currently_npa,             -- risk signal (NOT an exit)
    i.months_since_renewal_overdue
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL'
    AND i.is_migrated_for_evolve <> 'true'
    AND i.activation_date IS NOT NULL
    AND i.activation_date >= ADD_MONTHS(CURRENT_DATE, -24)   -- <<< 24-mo cohort (remove for full history)
    -- test/internal exclusion: confirmed MARGINAL (~147 items via @furlenco.com email); enable if desired:
    -- AND (i.user_details_emailid IS NULL OR CAST(i.user_details_emailid AS STRING) NOT LIKE '%@furlenco.com')
),
-- Leave via RETURN or TTO — from the gold churn engine (cross-system, IST, FULL/PARTIAL).
-- Deterministic dedup: rnk=1 can have >1 row per item (attachments); pick one explicitly rather
-- than relying on MAX() and the data staying internally consistent (latent-bug hardening).
churn AS (
  SELECT
    item_ids                       AS subscription_id,
    CAST(pickup_date AS DATE)      AS leave_date,
    Transaction_type               AS churn_txn_type,      -- return_item | rent_to_purchase_item
    churn_flag                     AS churn_flag,           -- FULL | PARTIAL
    post_ctd_pickup_days           AS post_ctd_pickup_days  -- +ve = left after paid period ended
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY pickup_date DESC, churn_flag) = 1
),
-- Leave via SWAP-OUT — not in the churn engine; sourced from swap_items
swap_out AS (
  SELECT si.item_id AS subscription_id, MIN(si.fulfillment_date) AS leave_date
  FROM furlenco_silver.order_management_systems_evolve.swap_items si
  WHERE si.action = 'SWAP_OUT' AND si.state = 'FULFILLED'
  GROUP BY si.item_id
),
-- Geography — snapshotted at order time (VALIDATED: city join works; ~18pt retention spread across cities)
addr AS (
  SELECT id AS address_id, city AS seg_city, state AS seg_region
  FROM furlenco_silver.order_management_systems_evolve.snapshotted_addresses
)
SELECT
  s.subscription_id,
  s.user_id,
  s.order_id,
  s.item_state,
  s.cohort_month,
  s.activation_date,
  COALESCE(c.leave_date, so.leave_date)                                             AS leave_date,
  CASE
    WHEN c.churn_txn_type = 'return_item'           THEN 'RETURN'
    WHEN c.churn_txn_type = 'rent_to_purchase_item' THEN 'TTO'      -- converted to ownership (not a lost customer)
    WHEN so.subscription_id IS NOT NULL             THEN 'SWAP_OUT'
    ELSE 'RETAINED'
  END                                                                               AS exit_type,
  c.churn_flag,                                                                       -- FULL / PARTIAL (return & TTO)
  c.post_ctd_pickup_days,
  (COALESCE(c.leave_date, so.leave_date) IS NULL)                                    AS is_retained,   -- right-censored
  DATEDIFF(COALESCE(c.leave_date, so.leave_date, CURRENT_DATE), s.activation_date)   AS tenure_days,
  -- segments (VALIDATED: tenure, autopay, price band, geography)
  a.seg_city,
  a.seg_region,
  s.monthly_base_price,
  s.seg_discount_amount,
  s.seg_plan_tenure_months,
  s.seg_autopay,
  -- risk signals (NOT exits)
  s.currently_npa,
  s.months_since_renewal_overdue
FROM scope_items s
LEFT JOIN churn    c  ON s.subscription_id = c.subscription_id
LEFT JOIN swap_out so ON s.subscription_id = so.subscription_id
LEFT JOIN addr     a  ON s.snapshotted_delivery_address_id = a.address_id
;

-- ============================ SECTION B: customer-lifetime rollup ======================
-- Wrap as a 2nd CREATE TABLE (…/customer_lifetime_rollup). 71.5% of customers hold 2+ subs;
-- more subs => stickier. TRUE win-back (lapsed then returned) = 7.6% of customers / 22,717
-- (QA-corrected & re-verified 2026-07-21; the earlier 10.8% "MAX(act)>MIN(leave)" proxy also
-- counted customers who added a sub after their first item left but never fully lapsed).
WITH churn AS (
  SELECT item_ids AS id, CAST(pickup_date AS DATE) AS leave_date
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE rnk = 1
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY pickup_date DESC) = 1
),
swp AS (
  SELECT item_id AS id, MIN(fulfillment_date) AS leave_date
  FROM furlenco_silver.order_management_systems_evolve.swap_items
  WHERE action = 'SWAP_OUT' AND state = 'FULFILLED' GROUP BY item_id
),
m AS (
  SELECT i.user_id, CAST(i.activation_date AS DATE) AS act, COALESCE(c.leave_date, s.leave_date) AS leave_date
  FROM furlenco_silver.order_management_systems_evolve.items i
  LEFT JOIN churn c ON i.id = c.id LEFT JOIN swp s ON i.id = s.id
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.is_migrated_for_evolve <> 'true'
    AND i.activation_date IS NOT NULL AND i.activation_date >= ADD_MONTHS(CURRENT_DATE, -24)
),
-- true win-back: an activation that happens after ALL of the customer's prior subs had left
seq AS (
  SELECT user_id, act, leave_date,
    COUNT(*)                     OVER (PARTITION BY user_id ORDER BY act ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_cnt,
    COUNT_IF(leave_date IS NULL) OVER (PARTITION BY user_id ORDER BY act ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_active_cnt,
    MAX(leave_date)              OVER (PARTITION BY user_id ORDER BY act ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS max_prior_leave
  FROM m
)
SELECT
  user_id,
  COUNT(*)                         AS total_subscriptions,
  COUNT_IF(leave_date IS NULL)     AS active_subscriptions_now,
  COUNT_IF(leave_date IS NOT NULL) AS left_subscriptions,
  MIN(act)                         AS first_activation,
  MAX(act)                         AS last_activation,
  MAX(leave_date)                  AS last_leave,
  (COUNT_IF(leave_date IS NULL) = 0) AS is_fully_churned,
  MAX(CASE WHEN prior_cnt > 0 AND prior_active_cnt = 0 AND act > max_prior_leave THEN 1 ELSE 0 END) = 1 AS is_true_winback
FROM seq
GROUP BY user_id
;

-- =========================== OPEN / FOLLOW-UP =========================================
--   * Product category : items.product_type_label is 100% NULL in scope. Join the product
--                         catalog dimension via catalog_item_id / product_group_id to get category.
--   * Deposit segment  : not in SMS Silver; source from gringotts_evolve payments/transactions.
--   * Test/internal    : @furlenco.com filter confirmed marginal (~147 items) — enable if desired (above).
--   * Renewal depth    : derived from the SMS renewals table (APPLIED renewals per item; item+bundle grains
--                        are mutually exclusive so summed). NOT completed_tenures (undocumented) and NOT rnk
--                        (that counts monthly billing cycles, a different metric). ~25% of churned never renew. See lens #3.
--   * TTO framing      : report retention both incl. and excl. TTO (buyout is a positive exit, ~1.4pt).
--   * Anomaly to probe : 3-month plans out-retain 6-month plans (contract-boundary effect?).
