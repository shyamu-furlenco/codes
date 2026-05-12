-- =============================================================================
-- Renewal Ledger — INSERT Query
-- Purpose : Append new renewal events to renewal_ledger.
--           Deduplicates on transaction_id to make the load idempotent.
--
-- STATUS  : v2 — full rewrite.
--           All incorrect sms.* / furbooks.* placeholder joins removed.
--           Replaced with confirmed source tables from CLAUDE.md.
--           Blocked columns retained as NULL with TODO comments.
--
-- USAGE   : Run incrementally, filtered by payment_date (IST):
--             WHERE (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'
--               AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'
--           Always test on dev schema first.
-- =============================================================================

WITH

-- -----------------------------------------------------------------------------
-- VAS: rank up to 2 VAS per renewal by post-tax amount descending
-- Table   : order_management_systems_evolve.value_added_services (confirmed)
-- Columns : name, payment_details, start_date, end_date — all confirmed
-- Filter  : state <> 'CANCELLED'; user_action_type = 'RENEWAL_TRANSACTION' — confirmed
-- vas_type values (FYI): AC_INSTALLATION_CHARGE, DELIVERY_CHARGE, FLEXI_CANCELLATION,
--   FURLENCO_CARE_PROGRAM, REACTIVE_SWAP_FEE, UNLMTD_FLEXI_CANCELLATION,
--   UNLMTD_FURLENCO_CARE_PROGRAM, UNLMTD_SWAP
-- per_month derived: amount / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0)
-- -----------------------------------------------------------------------------
vas_ranked AS (
    SELECT
        user_action_id,
        MAX(CASE WHEN rn = 1 THEN vas_name     END) AS vas1_name,
        MAX(CASE WHEN rn = 1 THEN amount       END) AS vas1_amount,
        MAX(CASE WHEN rn = 1 THEN per_month    END) AS vas1_per_month,
        MAX(CASE WHEN rn = 2 THEN vas_name     END) AS vas2_name,
        MAX(CASE WHEN rn = 2 THEN amount       END) AS vas2_amount,
        MAX(CASE WHEN rn = 2 THEN per_month    END) AS vas2_per_month
    FROM (
        SELECT
            user_action_id,
            name                                                             AS vas_name,
            JSON_EXTRACT_PATH_TEXT(
                payment_details,
                'payableAfterPaymentOffers', 'byCashPostTax'
            )::FLOAT                                                         AS amount,
            JSON_EXTRACT_PATH_TEXT(
                payment_details,
                'payableAfterPaymentOffers', 'byCashPostTax'
            )::FLOAT
                / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) AS per_month,
            ROW_NUMBER() OVER (
                PARTITION BY user_action_id
                ORDER BY JSON_EXTRACT_PATH_TEXT(
                    payment_details,
                    'payableAfterPaymentOffers', 'byCashPostTax'
                )::FLOAT DESC
            )                                                                AS rn
        FROM order_management_systems_evolve.value_added_services
        WHERE state <> 'CANCELLED'
          AND user_action_type = 'RENEWAL_TRANSACTION'
    )
    WHERE rn <= 2
    GROUP BY user_action_id
),

-- -----------------------------------------------------------------------------
-- latest_autopay: most recent mandate per user (active or deactivated)
-- Source: gringotts_evolve.autopay_mandates (confirmed schema from autopay.sql)
-- Columns confirmed: id, user_id, created_at, deactivated_at
-- NO activated_at column; NO order_id column — join only via user_id
-- -----------------------------------------------------------------------------
latest_autopay AS (
    SELECT
        user_id,
        id,
        created_at,
        deactivated_at
    FROM gringotts_evolve.autopay_mandates
    WHERE 1=1
    QUALIFY ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY created_at DESC) = 1
),

-- -----------------------------------------------------------------------------
-- order_plan_cte: tenure string at acquisition (e.g. '12M', '24M')
-- Source: first ACTIVE/DELIVERED state_transition snapshot per item
-- ⚠️ state_transitions table structure to verify with Akshay
-- -----------------------------------------------------------------------------
order_plan_cte AS (
    SELECT
        entity_id                                                            AS item_id,
        CONCAT(
            JSON_EXTRACT_PATH_TEXT("snapshot"::VARCHAR, 'tenureInMonths', true),
            'M'
        )                                                                    AS order_plan
    FROM order_management_systems_evolve.state_transitions
    WHERE entity_type = 'ITEM'
      AND to_state IN ('ACTIVE', 'DELIVERED')
    QUALIFY ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY created_at ASC) = 1
),

-- -----------------------------------------------------------------------------
-- exit_base: per-item exit event detection
-- (mirrors `base` CTE in rental_churn.sql — exact same logic)
--
-- For each item, detect whether exit was via return or TTO (rent-to-purchase).
--   exit_transaction_type = 'return_item'          → return exit
--   exit_transaction_type = 'rent_to_purchase_item' → TTO exit
--   exit_transaction_type = NULL                    → item still active
-- item_transaction_date = exit date in IST; CURRENT_DATE+1 when still active.
-- TTO detection: POSITION('paid' IN LOWER(payment_details)) > 0 (rental_churn.sql confirmed)
-- return_items.state != 'CANCELLED' (rental_churn.sql line 56 confirmed)
-- -----------------------------------------------------------------------------
exit_base AS (
    SELECT
        i.id                                                                 AS item_id,
        i.activation_date,
        i.user_id,
        i.pickup_date,
        CASE
            WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN NULL
            WHEN rtp_ord.created_at IS NULL                            THEN ri.return_id
            WHEN ri.created_at  IS NULL                               THEN rtp_items.rent_to_purchase_order_id
        END                                                                  AS exit_transaction_id,
        CASE
            WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN CURRENT_DATE + 1
            WHEN rtp_ord.created_at IS NULL                            THEN ri.created_at + INTERVAL '330 minutes'
            WHEN ri.created_at  IS NULL                               THEN rtp_ord.created_at + INTERVAL '330 minutes'
        END                                                                  AS item_transaction_date,
        CASE
            WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN NULL
            WHEN rtp_ord.created_at IS NULL                            THEN 'return_item'
            WHEN ri.created_at  IS NULL                               THEN 'rent_to_purchase_item'
        END                                                                  AS exit_transaction_type
    FROM order_management_systems_evolve.items i
    LEFT JOIN order_management_systems_evolve.return_items ri
        ON  ri.item_id = i.id
        AND ri.state  != 'CANCELLED'
    LEFT JOIN order_management_systems_evolve.rent_to_purchase_items rtp_items
        ON  rtp_items.item_id = i.id
        AND POSITION('paid' IN LOWER(rtp_items.payment_details)) > 0
    LEFT JOIN order_management_systems_evolve.rent_to_purchase_orders rtp_ord
        ON  rtp_ord.id = rtp_items.rent_to_purchase_order_id
    WHERE i.state != 'CANCELLED'
),

-- -----------------------------------------------------------------------------
-- exit_base1: self-join to find concurrent user items before each exit event
-- (mirrors `base1` CTE in rental_churn.sql — exact same logic)
--
-- For each item that has an actual exit (exit_transaction_id IS NOT NULL),
-- left-join back to exit_base to find all items by the same user that were
-- activated before the exit date. Used by fullorpartial_cte below.
-- -----------------------------------------------------------------------------
exit_base1 AS (
    SELECT
        eb.item_id                                                           AS base_item_id,
        eb.activation_date                                                   AS base_activation_date,
        eb.user_id                                                           AS base_user_id,
        eb.exit_transaction_id                                               AS base_transaction_id,
        eb.item_transaction_date                                             AS base_item_transaction_date,
        eb.exit_transaction_type                                             AS base_transaction_type,
        dummy.item_id,
        dummy.activation_date,
        dummy.item_transaction_date
    FROM exit_base eb
    LEFT JOIN exit_base dummy
        ON  dummy.user_id        = eb.user_id
        AND dummy.activation_date < eb.item_transaction_date
    WHERE eb.exit_transaction_id IS NOT NULL
),

-- -----------------------------------------------------------------------------
-- fullorpartial_cte: FULL or PARTIAL per exit transaction → New/Upsell by return date
-- (mirrors `fullorpartial` CTE in rental_churn.sql — VAR1 logic, exact same)
--
-- FULL    = COUNT(base_item_id) == COUNT(items with item_transaction_date >= base)
--           → all of user's items are exiting in this same transaction
--           → user is fully exiting → maps to 'New' (fresh start)
-- PARTIAL = some of user's items remain active → maps to 'Upsell'
--
-- This drives transaction_type_detail (return_request_date based) classification.
-- -----------------------------------------------------------------------------
fullorpartial_cte AS (
    SELECT DISTINCT
        base_transaction_id,
        base_user_id,
        base_transaction_type,
        CASE
            WHEN COUNT(DISTINCT base_item_id)
                 = COUNT(DISTINCT CASE
                       WHEN item_transaction_date >= base_item_transaction_date
                       THEN item_id
                       ELSE NULL
                   END)
            THEN 'New'       -- FULL: all of user's items are exiting together
            ELSE 'Upsell'    -- PARTIAL: user still has other active items
        END                                                                  AS new_upsell_by_return
    FROM exit_base1
    GROUP BY base_transaction_id, base_user_id, base_transaction_type
),

-- -----------------------------------------------------------------------------
-- churn_base: all non-cancelled items for pickup-date based classification
-- (mirrors `base_` CTE in rental_churn.sql — simplified: no ttto_base join needed
--  because pickup_date is a flat column directly on items)
-- -----------------------------------------------------------------------------
churn_base AS (
    SELECT
        i.id                                                                 AS item_id,
        i.user_id,
        i.order_id,
        i.activation_date,
        i.pickup_date
    FROM order_management_systems_evolve.items i
    WHERE i.state != 'CANCELLED'
),

-- -----------------------------------------------------------------------------
-- churn_counts_cte: at each item's pickup_date, count concurrent active items
-- for the same user (mirrors `churn_counts` CTE in rental_churn.sql — exact same)
--
-- later_items_count > 0 → user still has other items active at pickup → PARTIAL → 'Upsell'
-- later_items_count = 0 → this was user's last item → FULL → 'New'
-- Only items with a pickup_date are counted (still-active items use fallback logic)
-- -----------------------------------------------------------------------------
churn_counts_cte AS (
    SELECT
        b1.item_id,
        COUNT(DISTINCT b2.item_id)                                           AS later_items_count
    FROM churn_base b1
    LEFT JOIN churn_base b2
        ON  b2.user_id         = b1.user_id
        AND b2.item_id        <> b1.item_id
        AND b2.activation_date < b1.pickup_date
        AND (b2.pickup_date IS NULL OR b2.pickup_date > b1.pickup_date)
    WHERE b1.pickup_date IS NOT NULL
    GROUP BY b1.item_id
),

-- -----------------------------------------------------------------------------
-- churn_flag_cte: ACTIVE / FULL / PARTIAL per item based on pickup_date
-- (mirrors `final_tagged` CTE in rental_churn.sql — exact same logic)
-- ACTIVE  → no pickup_date yet; item still with customer
-- FULL    → picked up, no concurrent items at pickup → maps to 'New'
-- PARTIAL → picked up, other items active at pickup → maps to 'Upsell'
-- -----------------------------------------------------------------------------
churn_flag_cte AS (
    SELECT
        cb.item_id,
        CASE
            WHEN cb.pickup_date IS NULL   THEN 'ACTIVE'
            WHEN cc.later_items_count > 0 THEN 'PARTIAL'
            ELSE                               'FULL'
        END                                                                  AS churn_flag
    FROM churn_base cb
    LEFT JOIN churn_counts_cte cc ON cc.item_id = cb.item_id
),

-- -----------------------------------------------------------------------------
-- order_type_cte: 'TTO' | 'Swap In' | 'Swap Out' | 'New' | 'Upsell'
--
-- Priority (highest → lowest):
--   1. TTO       — exit_transaction_type = 'rent_to_purchase_item' (exit_base)
--   2. Swap In   — item came in via swap (⚠️ swap_items.action enum to verify)
--   3. Swap Out  — item went out via swap (⚠️ swap_items.action enum to verify)
--   4. Pickup-date based New/Upsell (churn_flag_cte — churn_counts pattern)
--      FULL=New, PARTIAL=Upsell — most definitive: actual pickup confirmed
--   5. Return-date based New/Upsell (fullorpartial_cte — transaction_type_detail pattern)
--      FULL=New, PARTIAL=Upsell — return initiated but pickup not yet confirmed
--   6. Activation-date fallback: concurrent items at acquisition time → 'Upsell' or 'New'
-- QUALIFY deduplicates in case multiple swap_items or return_items rows per item
-- -----------------------------------------------------------------------------
order_type_cte AS (
    SELECT
        i.id                                                                 AS item_id,
        CASE
            -- 1. TTO: confirmed paid rent-to-purchase (rental_churn.sql pattern)
            WHEN eb_tto.item_id      IS NOT NULL                         THEN 'TTO'
            -- 2. Swap In
            WHEN si.id               IS NOT NULL                         THEN 'Swap In'
            -- 3. Swap Out
            WHEN so.id               IS NOT NULL                         THEN 'Swap Out'
            -- 4. Pickup-date based New/Upsell (churn_flag_cte — churn_counts pattern)
            WHEN cf.churn_flag       = 'FULL'                            THEN 'New'
            WHEN cf.churn_flag       = 'PARTIAL'                         THEN 'Upsell'
            -- 5. Return-date based New/Upsell (fullorpartial_cte — VAR1 pattern)
            WHEN fp.new_upsell_by_return IS NOT NULL                     THEN fp.new_upsell_by_return
            -- 6. Activation-date fallback
            WHEN upsell.item_id      IS NOT NULL                         THEN 'Upsell'
            ELSE                                                               'New'
        END                                                                  AS order_type
    FROM order_management_systems_evolve.items i

    -- 1. TTO: join exit_base filtered to rent_to_purchase exits
    LEFT JOIN exit_base eb_tto
        ON  eb_tto.item_id             = i.id
        AND eb_tto.exit_transaction_type = 'rent_to_purchase_item'

    -- 2 & 3. Swap In / Swap Out (⚠️ action enum values not confirmed — assumed 'SWAP_IN'/'SWAP_OUT')
    LEFT JOIN order_management_systems_evolve.swap_items si
        ON  si.item_id = i.id
        AND si.action  = 'SWAP_IN'
    LEFT JOIN order_management_systems_evolve.swap_items so
        ON  so.item_id = i.id
        AND so.action  = 'SWAP_OUT'

    -- 4. Pickup-date based New/Upsell (churn_flag_cte)
    LEFT JOIN churn_flag_cte cf ON cf.item_id = i.id

    -- 5. Return-date based New/Upsell:
    --    item → return_items (to get return_id) → fullorpartial_cte (on base_transaction_id)
    LEFT JOIN exit_base eb_ret
        ON  eb_ret.item_id             = i.id
        AND eb_ret.exit_transaction_type = 'return_item'
    LEFT JOIN fullorpartial_cte fp
        ON  fp.base_transaction_id   = eb_ret.exit_transaction_id
        AND fp.base_transaction_type = 'return_item'

    -- 6. Activation-date fallback: was another item active when this one was acquired?
    LEFT JOIN (
        SELECT DISTINCT i_curr.id AS item_id
        FROM order_management_systems_evolve.items i_curr
        INNER JOIN order_management_systems_evolve.items i_prior
            ON  i_prior.user_id         = i_curr.user_id
            AND i_prior.id             <> i_curr.id
            AND i_prior.state NOT IN ('CANCELLED')
            AND i_prior.activation_date < i_curr.activation_date
            AND (i_prior.pickup_date IS NULL OR i_prior.pickup_date > i_curr.activation_date)
        WHERE i_curr.state NOT IN ('CANCELLED')
    ) upsell ON upsell.item_id = i.id

    WHERE i.state NOT IN ('CANCELLED')
    QUALIFY ROW_NUMBER() OVER (PARTITION BY i.id ORDER BY i.id) = 1
),

-- -----------------------------------------------------------------------------
-- return_cte: earliest return per item + FULL/PARTIAL type
-- FULL  = all non-cancelled items in the same order were returned
-- PARTIAL = only some items in the order were returned
-- One row per item (earliest return by created_at)
-- -----------------------------------------------------------------------------
return_cte AS (
    SELECT
        ri.item_id,
        MIN(ret.created_at) OVER (PARTITION BY ri.item_id)::DATE            AS return_request_date,
        CASE
            WHEN COUNT(ri.id) OVER (PARTITION BY ret.id)
                 >= order_counts.total_items
            THEN 'FULL'
            ELSE 'PARTIAL'
        END                                                                  AS return_type
    FROM order_management_systems_evolve.return_items ri
    INNER JOIN order_management_systems_evolve.returns ret
        ON ret.id = ri.return_id
    INNER JOIN order_management_systems_evolve.items item_for_order
        ON item_for_order.id = ri.item_id
    INNER JOIN (
        SELECT order_id, COUNT(*) AS total_items
        FROM order_management_systems_evolve.items
        WHERE state NOT IN ('CANCELLED')
        GROUP BY order_id
    ) order_counts ON order_counts.order_id = item_for_order.order_id
    WHERE ri.state != 'CANCELLED'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY ri.item_id ORDER BY ret.created_at ASC) = 1
),

-- -----------------------------------------------------------------------------
-- pickup_type_cte: FULL if every non-cancelled item in the order has a
-- pickup_date; PARTIAL otherwise. One row per item.
-- pickup_date itself comes directly from it_entity.pickup_date — no extra join.
-- -----------------------------------------------------------------------------
pickup_type_cte AS (
    SELECT DISTINCT
        id                                                                   AS item_id,
        CASE
            WHEN SUM(CASE WHEN pickup_date IS NOT NULL THEN 1 ELSE 0 END)
                     OVER (PARTITION BY order_id)
                 = COUNT(id) OVER (PARTITION BY order_id)
            THEN 'FULL'
            ELSE 'PARTIAL'
        END                                                                  AS pickup_type
    FROM order_management_systems_evolve.items
    WHERE state NOT IN ('CANCELLED')
)

-- =============================================================================
-- INSERT
-- =============================================================================

INSERT INTO renewal_ledger (
    -- Product / Entity
    entity_type,
    entity_id,
    bundle_id,
    entity_name,
    base_price,
    -- User
    user_id,
    contact,
    user_name,
    email_id,
    fur_id,
    -- Order
    order_id,
    order_plan,
    order_coupon,
    order_date,
    activation_date,
    order_type,
    return_request_date,
    pickup_date,
    -- Revenue Loss
    revenue_loss_date,
    revenue_loss,
    -- Return / Pickup
    return_type,
    pickup_type,
    -- Autopay
    is_migrated_for_evolve,
    is_autopay_enabled,
    autopay_activation_date,
    autopay_deactivation_date,
    -- Discounts & Coupons
    ufdiscount_config,
    ufdiscount_amt,
    coupon,
    coupon_discount_amount,
    renewal_discountfactor,
    coupon_amount_per_month,
    -- Payment / Billing
    payment_date,
    charge_till_date,
    applicable_on,
    -- Revenue Metrics
    brpu,
    arpu,
    -- TTO
    tto_amount,
    tto_coupon,
    -- VAS
    vas1,
    vas1_amount,
    per_month_vas1,
    vas2,
    vas2_amount,
    per_month_vas2,
    -- Transaction
    transaction_type,
    transaction_id,
    transaction_type_detail,
    -- Segmentation
    acquisition_segment,
    segment_snapshot,
    vertical,
    -- Audit
    updated_at
)

SELECT

    -- -------------------------------------------------------------------------
    -- Product / Entity  [order_management_systems_evolve]
    -- -------------------------------------------------------------------------
    r.entity_type                                                            AS entity_type,
    r.entity_id                                                              AS entity_id,
    it.bundle_id                                                             AS bundle_id,          -- non-null only when entity_type = 'BUNDLE'
    COALESCE(it.name, it_entity.name)                                        AS entity_name,        -- BUNDLE path → it.name; ITEM path → it_entity.name
    JSON_EXTRACT_PATH_TEXT(it_entity.pricing_details, 'basePrice')::NUMERIC(12,2) AS base_price,  -- confirmed from rental_churn.sql: items.pricing_details → basePrice

    -- -------------------------------------------------------------------------
    -- User  [JSONB from items.user_details — no separate users table in SMS]
    -- user_details JSONB structure: { name, emailId, contactNo }
    -- -------------------------------------------------------------------------
    rt.user_id                                                               AS user_id,
    JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'contactNo')              AS contact,
    JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'name')                   AS user_name,
    JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'emailId')                AS email_id,
    pay.customer_identifier                                                  AS fur_id,

    -- -------------------------------------------------------------------------
    -- Order  [order_management_systems_evolve.orders via items.order_id]
    -- order_date = orders.created_at (when order placed — not activation date)
    -- activation_date = items.activation_date (delivery date = subscription start)
    -- -------------------------------------------------------------------------
    it_entity.order_id                                                       AS order_id,
    op.order_plan                                                            AS order_plan,
    o.coupon_code                                                            AS order_coupon,        -- ⚠️ verify column name exists in orders table
    o.created_at::DATE                                                       AS order_date,
    it_entity.activation_date                                                AS activation_date,
    ot.order_type                                                            AS order_type,
    ret_cte.return_request_date                                              AS return_request_date,
    it_entity.pickup_date                                                    AS pickup_date,

    -- -------------------------------------------------------------------------
    -- Revenue Loss  [CTD + 1 day confirmed; revenue_loss formula blocked]
    -- -------------------------------------------------------------------------
    DATEADD(day, 1, it_entity.charged_till_date)                            AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                      AS revenue_loss,        -- TODO: formula not defined — ask Akshay

    -- -------------------------------------------------------------------------
    -- Return / Pickup
    -- -------------------------------------------------------------------------
    ret_cte.return_type                                                      AS return_type,
    CASE
        WHEN it_entity.pickup_date IS NULL THEN NULL
        ELSE ptc.pickup_type
    END                                                                      AS pickup_type,

    -- -------------------------------------------------------------------------
    -- Autopay  [gringotts_evolve.autopay_mandates — NOT sms]
    -- confirmed columns: id, user_id, created_at (activation), deactivated_at
    -- is_autopay_enabled = TRUE only when latest mandate has no deactivated_at
    -- -------------------------------------------------------------------------
    COALESCE(it_entity.is_migrated_for_evolve, FALSE)                       AS is_migrated_for_evolve,
    CASE
        WHEN am.id IS NOT NULL AND am.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
    END                                                                      AS is_autopay_enabled,
    am.created_at::DATE                                                      AS autopay_activation_date,
    am.deactivated_at::DATE                                                  AS autopay_deactivation_date,

    -- -------------------------------------------------------------------------
    -- Discounts & Coupons  [furbooks_evolve.revenue_recognitions — monetary_components JSON]
    -- JSON structure: monetary_components → discounts → [{amount, catalogReferenceId, code}]
    -- ⚠️ ufdiscount_amt: UF-specific discount — exact index/path to verify with Akshay
    -- ⚠️ ufdiscount_config: source JSON path not confirmed — NULL until resolved
    -- ⚠️ renewal_discountfactor: source column not confirmed — NULL until resolved
    -- -------------------------------------------------------------------------
    NULL::VARCHAR(100)                                                       AS ufdiscount_config,   -- TODO: JSON path not confirmed — ask Akshay
    JSON_EXTRACT_PATH_TEXT(
        rr.monetary_components, 'discounts', '0', 'amount'
    )::NUMERIC(12,2)                                                         AS ufdiscount_amt,      -- ⚠️ assumes index 0 is UF discount — verify with Akshay
    JSON_EXTRACT_PATH_TEXT(
        rr.monetary_components, 'discounts', '0', 'code'
    )                                                                        AS coupon,
    JSON_EXTRACT_PATH_TEXT(
        rr.monetary_components, 'discounts', '0', 'amount'
    )::NUMERIC(12,2)                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                      AS renewal_discountfactor, -- TODO: source column not confirmed — ask Akshay
    JSON_EXTRACT_PATH_TEXT(
        rr.monetary_components, 'discounts', '0', 'amount'
    )::NUMERIC(12,2)
        / NULLIF(r.tenure_in_months, 0)                                      AS coupon_amount_per_month,

    -- -------------------------------------------------------------------------
    -- Payment / Billing  [gringotts_evolve + order_management_systems_evolve]
    -- -------------------------------------------------------------------------
    (pay.created_at + INTERVAL '330 minutes')                               AS payment_date,         -- UTC → IST
    it_entity.charged_till_date                                             AS charge_till_date,
    r.applicable_on                                                          AS applicable_on,

    -- -------------------------------------------------------------------------
    -- Revenue Metrics
    -- -------------------------------------------------------------------------
    NULL::NUMERIC(12,2)                                                      AS brpu,                -- TODO: source column not confirmed — ask Akshay
    pay.amount                                                               AS arpu,

    -- -------------------------------------------------------------------------
    -- TTO  [order_management_systems_evolve.rent_to_purchase_items]
    -- tto_coupon column not confirmed in rent_to_purchase_items — NULL until resolved
    -- -------------------------------------------------------------------------
    JSON_EXTRACT_PATH_TEXT(
        rtp.payment_details,
        'payableAfterPaymentOffers', 'byCashPostTax'
    )::NUMERIC(12,2)                                                         AS tto_amount,
    NULL::VARCHAR(100)                                                       AS tto_coupon,          -- TODO: column not confirmed — ask Akshay

    -- -------------------------------------------------------------------------
    -- VAS  [order_management_systems_evolve.value_added_services — via CTE]
    -- name, payment_details, start_date, end_date all confirmed
    -- -------------------------------------------------------------------------
    vas_ranked.vas1_name                                                     AS vas1,
    vas_ranked.vas1_amount                                                   AS vas1_amount,
    vas_ranked.vas1_per_month                                                AS per_month_vas1,
    vas_ranked.vas2_name                                                     AS vas2,
    vas_ranked.vas2_amount                                                   AS vas2_amount,
    vas_ranked.vas2_per_month                                                AS per_month_vas2,

    -- -------------------------------------------------------------------------
    -- Transaction  [gringotts_evolve + order_management_systems_evolve]
    -- -------------------------------------------------------------------------
    'Renewal'                                                                AS transaction_type,
    pay.id                                                                   AS transaction_id,
    r.type                                                                   AS transaction_type_detail,

    -- -------------------------------------------------------------------------
    -- Segmentation  [orders.segments_snapshot JSONB]
    -- JSON structure: { segments: [...] } — index 0 = acquisition segment
    -- ⚠️ exact JSON path and segment values to verify with Akshay
    -- -------------------------------------------------------------------------
    JSON_EXTRACT_PATH_TEXT(o.segments_snapshot::VARCHAR, 'segments', '0')   AS acquisition_segment,
    JSON_EXTRACT_PATH_TEXT(o.segments_snapshot::VARCHAR, 'segments', '0')   AS segment_snapshot,
    rt.vertical                                                              AS vertical,

    -- -------------------------------------------------------------------------
    -- Audit
    -- -------------------------------------------------------------------------
    GETDATE()                                                                AS updated_at

-- =============================================================================
-- FROM / JOIN
-- Spine: gringotts_evolve.Payments → renewal_transactions → renewals (confirmed)
-- =============================================================================

FROM gringotts_evolve.Payments pay

    -- Renewal transaction spine (confirmed)
    INNER JOIN order_management_systems_evolve.renewal_transactions rt
        ON rt.payment_id = pay.id

    INNER JOIN order_management_systems_evolve.renewals r
        ON r.renewal_transaction_id = rt.id

    -- BUNDLE path: provides bundle_id and entity_name for entity_type = 'BUNDLE'
    LEFT JOIN order_management_systems_evolve.items it
        ON it.bundle_id = r.entity_id
       AND r.entity_type = 'BUNDLE'

    -- ITEM entity path: provides user_details (JSONB), lifecycle dates, order_id
    -- Applies when entity_type = 'ITEM'; also used as entity_name fallback
    LEFT JOIN order_management_systems_evolve.items it_entity
        ON it_entity.id = r.entity_id
       AND r.entity_type = 'ITEM'

    -- Order (via items.order_id — NOT via Payments.order_id which doesn't exist)
    LEFT JOIN order_management_systems_evolve.orders o
        ON o.id = it_entity.order_id

    -- Revenue recognitions (confirmed)
    LEFT JOIN furbooks_evolve.revenue_recognitions rr
        ON rr.external_reference_id    = r.id
       AND rr.external_reference_type  = 'RENEWAL'
       AND rr.accountable_entity_type  = r.entity_type
       AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')

    -- Autopay: most recent mandate per user (from gringotts — NOT sms)
    -- Created_at = activation date; deactivated_at = deactivation date (NULL if still active)
    LEFT JOIN latest_autopay am
        ON am.user_id = rt.user_id

    -- TTO
    LEFT JOIN order_management_systems_evolve.rent_to_purchase_items rtp
        ON rtp.item_id  = r.entity_id
       AND r.entity_type = 'ITEM'

    -- VAS ranking CTE
    LEFT JOIN vas_ranked
        ON vas_ranked.user_action_id = rt.id

    -- Return data (return_request_date, return_type FULL/PARTIAL)
    LEFT JOIN return_cte ret_cte
        ON ret_cte.item_id  = r.entity_id
       AND r.entity_type = 'ITEM'

    -- Pickup type (FULL/PARTIAL — derived; pickup_date comes from it_entity directly)
    LEFT JOIN pickup_type_cte ptc
        ON ptc.item_id  = r.entity_id
       AND r.entity_type = 'ITEM'

    -- Order plan (tenure at acquisition from state_transitions)
    LEFT JOIN order_plan_cte op
        ON op.item_id   = r.entity_id
       AND r.entity_type = 'ITEM'

    -- Order type (New / Upsell / Swap In / Swap Out / Return)
    LEFT JOIN order_type_cte ot
        ON ot.item_id   = r.entity_id
       AND r.entity_type = 'ITEM'

-- =============================================================================
-- WHERE
-- =============================================================================

WHERE
    -- Successful payments only (status = 2 confirmed)
    pay.status = 2

    -- Incremental load: filter by payment date (IST)
    -- Adjust date range per ETL schedule (daily, weekly, etc.)
    AND (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'           -- ⚠️ parameterize in ETL
    AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'           -- ⚠️ parameterize in ETL

    -- Deduplication guard: skip rows already loaded
    AND NOT EXISTS (
        SELECT 1
        FROM renewal_ledger rl
        WHERE rl.transaction_id = pay.id
    );


-- =============================================================================
-- POST-LOAD VALIDATION QUERIES
-- Run these after each INSERT to verify correctness
-- =============================================================================

/*

-- 1. Row count for the loaded date range
SELECT COUNT(*)
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01';


-- 2. Duplicate transaction_id check (must return 0 rows)
SELECT transaction_id, COUNT(*) AS cnt
FROM renewal_ledger
GROUP BY transaction_id
HAVING COUNT(*) > 1
LIMIT 20;


-- 3. NULL check on required columns (must return 0 for each)
SELECT
    SUM(CASE WHEN entity_type    IS NULL THEN 1 ELSE 0 END) AS null_entity_type,
    SUM(CASE WHEN user_id        IS NULL THEN 1 ELSE 0 END) AS null_user_id,
    SUM(CASE WHEN order_id       IS NULL THEN 1 ELSE 0 END) AS null_order_id,
    SUM(CASE WHEN payment_date   IS NULL THEN 1 ELSE 0 END) AS null_payment_date,
    SUM(CASE WHEN transaction_id IS NULL THEN 1 ELSE 0 END) AS null_transaction_id,
    SUM(CASE WHEN vertical       IS NULL THEN 1 ELSE 0 END) AS null_vertical
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01';


-- 4. JSONB extraction spot-check: contact/user_name/email_id should not be NULL
SELECT
    SUM(CASE WHEN contact   IS NULL THEN 1 ELSE 0 END) AS null_contact,
    SUM(CASE WHEN user_name IS NULL THEN 1 ELSE 0 END) AS null_user_name,
    SUM(CASE WHEN email_id  IS NULL THEN 1 ELSE 0 END) AS null_email_id
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01';


-- 5. activation_date spot-check: should match known delivery dates
SELECT entity_id, activation_date, order_date, payment_date
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01'
ORDER BY payment_date DESC
LIMIT 20;


-- 6. Return/pickup type check: should be 'FULL' or 'PARTIAL' for returned items
SELECT return_type, pickup_type, COUNT(*) AS cnt
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01'
GROUP BY 1, 2
ORDER BY 1, 2;


-- 7. Idempotency check: re-run same date range → must produce 0 new rows
--    (Run the INSERT again and verify row count does not change)
SELECT COUNT(*)
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01';


-- 8. Autopay spot-check: autopay_activation_date populated for users with known autopay
SELECT
    user_id,
    is_autopay_enabled,
    autopay_activation_date,
    autopay_deactivation_date
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01'
  AND is_autopay_enabled = TRUE
LIMIT 20;


-- 9. Breakdown by vertical and transaction_type_detail
SELECT vertical, transaction_type_detail, COUNT(*) AS cnt
FROM renewal_ledger
WHERE payment_date >= '2025-01-01'
  AND payment_date  < '2025-02-01'
GROUP BY 1, 2
ORDER BY 1, 2;

*/
