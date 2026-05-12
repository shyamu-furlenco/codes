
WITH

-- =============================================================================
-- items_base: Single scan of items table (replaces ~17 redundant scans)
-- =============================================================================
    items_base AS (
        SELECT id, user_id, order_id, bundle_id, plan_id, name, vertical,
               activation_date, pickup_date, charged_till_date, tenure_in_months,
               pricing_details, user_details, is_migrated_for_evolve, currently_npa
        FROM order_management_systems_evolve.items
        WHERE state != 'CANCELLED'
          AND id = 11106174  -- ⚠️ TEST FILTER: Remove before production deployment
    ),

-- =============================================================================
-- VAS CTEs
-- =============================================================================
    vas_by_type AS (
        SELECT
            entity_id,
            entity_type,
            user_action_type,
            MAX(CASE WHEN type = 'DELIVERY_CHARGE'
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::NUMERIC(12,2) END)                                        AS delivery_charge_amount,
            MAX(CASE WHEN type = 'DELIVERY_CHARGE'
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS delivery_charge_per_month,
            MAX(CASE WHEN type = 'AC_INSTALLATION_CHARGE'
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::NUMERIC(12,2) END)                                        AS ac_installation_amount,
            MAX(CASE WHEN type = 'AC_INSTALLATION_CHARGE'
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS ac_installation_per_month,
            MAX(CASE WHEN type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::NUMERIC(12,2) END)                                        AS flexi_cancellation_amount,
            MAX(CASE WHEN type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS flexi_cancellation_per_month,
            MAX(CASE WHEN type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::NUMERIC(12,2) END)                                        AS care_program_amount,
            MAX(CASE WHEN type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS care_program_per_month,
            MAX(CASE WHEN type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::NUMERIC(12,2) END)                                        AS swap_fee_amount,
            MAX(CASE WHEN type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
                         THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
                                             payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
                                     ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS swap_fee_per_month
        FROM order_management_systems_evolve.value_added_services
        WHERE state <> 'CANCELLED'
          AND user_action_type IN ('CART_CHECKOUT', 'RENEWAL_TRANSACTION', 'SWAP')
        GROUP BY entity_id, entity_type, user_action_type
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
-- segmentation_cte: acquisition segment per order from segmentation_evolve
-- Source: segmentation_evolve.segment_users → segments
-- Join key: reference_id = order_id, reference_entity = 'ORDER'
-- Dedup: latest segment per order (by created_at DESC)
-- Replaces: orders.segments_snapshot JSONB extraction
-- -----------------------------------------------------------------------------
    segmentation_cte AS (
SELECT
    su.reference_id::BIGINT                                               AS order_id,
    s.name                                                                AS segment_name
FROM segmentation_evolve.segment_users su
    INNER JOIN segmentation_evolve.segments s
ON s.id = su.segment_id
WHERE su.reference_entity = 'ORDER'
  AND su.deleted_at IS NULL
  AND s.deleted_at IS NULL
    QUALIFY ROW_NUMBER() OVER (PARTITION BY su.reference_id ORDER BY su.created_at DESC) = 1
    ),

-- -----------------------------------------------------------------------------
-- order_plan_cte: tenure string + coupon/discount at acquisition (e.g. '12M', '24M')
-- Source: analytics.item_state_transition (filtered by ORDER_PAYMENT_SUCCEEDED event)
-- Also provides code_1..code_4, code_1_discount..code_4_discount, pre_tax, post_tax
-- Used as fallback when Furbooks coupon/discount data is NULL
-- -----------------------------------------------------------------------------
    order_plan_cte AS (
SELECT
    item_id,
    CONCAT(tenures, 'M')                                                  AS order_plan,
    code_1,
    code_1_discount::NUMERIC(12,2)                                            AS code_1_discount,
    code_2,
    code_2_discount::NUMERIC(12,2)                                            AS code_2_discount,
    code_3,
    code_3_discount::NUMERIC(12,2)                                            AS code_3_discount,
    code_4,
    code_4_discount::NUMERIC(12,2)                                            AS code_4_discount,
    pre_tax,
    post_tax
FROM analytics.item_state_transition
WHERE event_name = 'ORDER_PAYMENT_SUCCEEDED'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY item_id ORDER BY created_at ASC) = 1
    ),

-- -----------------------------------------------------------------------------
-- swap_in_cte: deduplicated set of items that arrived via a swap
-- DISTINCT: one row per item regardless of multiple swap_items records
-- ⚠️ swap_items.action enum values assumed as 'SWAP_IN' / 'SWAP_OUT' — verify
-- -----------------------------------------------------------------------------
    swap_in_cte AS (
SELECT DISTINCT item_id
FROM order_management_systems_evolve.swap_items
WHERE action = 'SWAP_IN'
    ),

-- -----------------------------------------------------------------------------
-- swap_out_cte: deduplicated set of items that left via a swap
-- -----------------------------------------------------------------------------
    swap_out_cte AS (
SELECT DISTINCT item_id
FROM order_management_systems_evolve.swap_items
WHERE action = 'SWAP_OUT'
    ),


    rtp_deduped AS (
SELECT
    rtp_i.item_id,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
    rtp_i.payment_details,
    'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2)                                                 AS tto_amount
FROM order_management_systems_evolve.rent_to_purchase_items rtp_i
    INNER JOIN order_management_systems_evolve.rent_to_purchase_orders rtp_o
ON rtp_o.id = rtp_i.rent_to_purchase_order_id
WHERE POSITION('paid' IN LOWER(rtp_i.payment_details)) > 0
    QUALIFY ROW_NUMBER() OVER (PARTITION BY rtp_i.item_id ORDER BY rtp_o.created_at DESC) = 1
    ),

    exit_base AS (
SELECT
    i.id                                                                  AS item_id,
    i.activation_date,
    i.user_id,
    i.pickup_date,
    CASE
    WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN NULL
    WHEN rtp_ord.created_at IS NULL                            THEN ri.return_id
    WHEN ri.created_at  IS NULL                                THEN rtp_items.rent_to_purchase_order_id
    ELSE                                                             rtp_items.rent_to_purchase_order_id  -- both exist: TTO takes priority
    END                                                                   AS exit_transaction_id,
    CASE
    WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN CURRENT_DATE + 1
    WHEN rtp_ord.created_at IS NULL                            THEN ri.created_at + INTERVAL '330 minutes'
    WHEN ri.created_at  IS NULL                                THEN rtp_ord.created_at + INTERVAL '330 minutes'
    ELSE                                                             rtp_ord.created_at + INTERVAL '330 minutes'  -- both exist: TTO takes priority
    END                                                                   AS item_transaction_date,
    CASE
    WHEN ri.created_at  IS NULL AND rtp_ord.created_at IS NULL THEN NULL
    WHEN rtp_ord.created_at IS NULL                            THEN 'return_item'
    WHEN ri.created_at  IS NULL                                THEN 'rent_to_purchase_item'
    ELSE                                                             'rent_to_purchase_item'  -- both exist: TTO takes priority
    END                                                                   AS exit_transaction_type
FROM items_base i
    LEFT JOIN order_management_systems_evolve.return_items ri
ON  ri.item_id = i.id
    AND ri.state  != 'CANCELLED'
    LEFT JOIN order_management_systems_evolve.rent_to_purchase_items rtp_items
    ON  rtp_items.item_id = i.id
    AND POSITION('paid' IN LOWER(rtp_items.payment_details)) > 0
    LEFT JOIN order_management_systems_evolve.rent_to_purchase_orders rtp_ord
    ON  rtp_ord.id = rtp_items.rent_to_purchase_order_id
    QUALIFY ROW_NUMBER() OVER (
    PARTITION BY i.id
    ORDER BY
-- TTO takes priority over return; latest event first within each type
    CASE
    WHEN rtp_ord.created_at IS NOT NULL THEN 0
    WHEN ri.created_at      IS NOT NULL THEN 1
    ELSE 2
    END,
    COALESCE(rtp_ord.created_at, ri.created_at, CURRENT_DATE) DESC
    ) = 1
    ),

-- -----------------------------------------------------------------------------
-- exit_base1: self-join to find concurrent user items before each exit event
-- (mirrors `base1` CTE in rental_churn.sql — exact same logic)
-- -----------------------------------------------------------------------------
    exit_base1 AS (
SELECT
    eb.item_id                                                            AS base_item_id,
    eb.activation_date                                                    AS base_activation_date,
    eb.user_id                                                            AS base_user_id,
    eb.exit_transaction_id                                                AS base_transaction_id,
    eb.item_transaction_date                                              AS base_item_transaction_date,
    eb.exit_transaction_type                                              AS base_transaction_type,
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
-- GROUP BY already collapses duplicates; DISTINCT was redundant.
-- -----------------------------------------------------------------------------
    fullorpartial_cte AS (
SELECT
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
    THEN 'New'
    ELSE 'Upsell'
    END                                                                   AS new_upsell_by_return
FROM exit_base1
GROUP BY base_transaction_id, base_user_id, base_transaction_type
    ),

-- -----------------------------------------------------------------------------
-- churn_counts_cte: OPTIMIZED — uses window function instead of self-join
-- Original O(n²) self-join replaced with O(n log n) window
-- -----------------------------------------------------------------------------
    churn_counts_cte AS (
        SELECT
            id                                                                AS item_id,
            user_id,
            COUNT(*) OVER (PARTITION BY user_id) - 1                          AS concurrent_items_count,
            pickup_date
        FROM items_base
        WHERE pickup_date IS NOT NULL
    ),

-- -----------------------------------------------------------------------------
-- churn_flag_cte: ACTIVE / FULL / PARTIAL per item based on pickup_date
-- -----------------------------------------------------------------------------
    churn_flag_cte AS (
        SELECT
            ib.id                                                             AS item_id,
            CASE
                WHEN ib.pickup_date IS NULL             THEN 'ACTIVE'
                WHEN cc.concurrent_items_count > 0     THEN 'PARTIAL'
                ELSE                                        'FULL'
            END                                                               AS churn_flag
        FROM items_base ib
        LEFT JOIN churn_counts_cte cc ON cc.item_id = ib.id
    ),

    -- -----------------------------------------------------------------------------
-- upsell_cte: items where another active item already existed at acquisition
-- Pre-computed from items_base to avoid inline double-scan.
-- -----------------------------------------------------------------------------
    upsell_cte AS (
SELECT DISTINCT ib_curr.id AS item_id
FROM items_base ib_curr
    INNER JOIN items_base ib_prior
ON  ib_prior.user_id         = ib_curr.user_id
    AND ib_prior.id             <> ib_curr.id
    AND ib_prior.activation_date < ib_curr.activation_date
    AND (ib_prior.pickup_date IS NULL OR ib_prior.pickup_date > ib_curr.activation_date)
    ),

    -- -----------------------------------------------------------------------------
-- order_type_cte: 'TTO' | 'Swap In' | 'Swap Out' | 'New' | 'Upsell'
--
-- Uses items_base directly.
-- -----------------------------------------------------------------------------
    order_type_cte AS (
SELECT
    ib.id                                                                 AS item_id,
    CASE
    -- 1. TTO: confirmed paid rent-to-purchase
    WHEN eb_tto.item_id      IS NOT NULL                          THEN 'TTO'
    -- 2. Swap In
    WHEN si.item_id          IS NOT NULL                          THEN 'Swap In'
    -- 3. Swap Out
    WHEN so.item_id          IS NOT NULL                          THEN 'Swap Out'
    -- 4. Pickup-date based New/Upsell (churn_flag_cte — churn_counts pattern)
    WHEN cf.churn_flag       = 'FULL'                             THEN 'New'
    WHEN cf.churn_flag       = 'PARTIAL'                          THEN 'Upsell'
    -- 5. Return-date based New/Upsell (fullorpartial_cte — VAR1 pattern)
    WHEN fp.new_upsell_by_return IS NOT NULL                      THEN fp.new_upsell_by_return
    -- 6. Activation-date fallback (pre-computed in upsell_cte)
    WHEN upsell.item_id      IS NOT NULL                          THEN 'Upsell'
    ELSE                                                                'New'
    END                                                                   AS order_type
FROM items_base ib

    -- 1. TTO
    LEFT JOIN exit_base eb_tto
ON  eb_tto.item_id               = ib.id
    AND eb_tto.exit_transaction_type = 'rent_to_purchase_item'

    -- 2. Swap In (pre-deduplicated)
    LEFT JOIN swap_in_cte si  ON si.item_id  = ib.id

    -- 3. Swap Out (pre-deduplicated)
    LEFT JOIN swap_out_cte so ON so.item_id  = ib.id

    -- 4. Pickup-date based New/Upsell
    LEFT JOIN churn_flag_cte cf ON cf.item_id = ib.id

    -- 5. Return-date based New/Upsell
    LEFT JOIN exit_base eb_ret
    ON  eb_ret.item_id               = ib.id
    AND eb_ret.exit_transaction_type = 'return_item'
    LEFT JOIN fullorpartial_cte fp
    ON  fp.base_transaction_id   = eb_ret.exit_transaction_id
    AND fp.base_transaction_type = 'return_item'

    -- 6. Activation-date fallback (pre-computed)
    LEFT JOIN upsell_cte upsell ON upsell.item_id = ib.id
    ),

    -- -----------------------------------------------------------------------------
-- return_cte: earliest return per item + FULL/PARTIAL type
-- -----------------------------------------------------------------------------
    return_cte AS (
SELECT
    ri.item_id,
    MIN(ret.created_at) OVER (PARTITION BY ri.item_id)::DATE             AS return_request_date,
    CASE
    WHEN COUNT(ri.id) OVER (PARTITION BY ret.id)
    >= order_counts.total_items
    THEN 'FULL'
    ELSE 'PARTIAL'
    END                                                                   AS return_type
FROM order_management_systems_evolve.return_items ri
    INNER JOIN order_management_systems_evolve.returns ret
ON ret.id = ri.return_id
    INNER JOIN items_base ib
    ON ib.id = ri.item_id
    INNER JOIN (
    SELECT order_id, COUNT(*) AS total_items
    FROM items_base
    GROUP BY order_id
    ) order_counts ON order_counts.order_id = ib.order_id
WHERE ri.state != 'CANCELLED'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY ri.item_id ORDER BY ret.created_at ASC) = 1
    ),

-- -----------------------------------------------------------------------------
-- pickup_type_cte: FULL if every non-cancelled item in the order has a
-- pickup_date; PARTIAL otherwise. One row per item.
-- -----------------------------------------------------------------------------
    pickup_type_cte AS (
SELECT DISTINCT
    id                                                                    AS item_id,
    CASE
    WHEN SUM(CASE WHEN pickup_date IS NOT NULL THEN 1 ELSE 0 END)
    OVER (PARTITION BY order_id)
    = COUNT(id) OVER (PARTITION BY order_id)
    THEN 'FULL'
    ELSE 'PARTIAL'
    END                                                                   AS pickup_type
FROM items_base
    ),

-- -----------------------------------------------------------------------------
-- rr_entity_latest: latest valid revenue_recognition per (entity_id, entity_type)
-- Used for TTO and Return segments — no external_reference_type exists in
-- furbooks_evolve.revenue_recognitions for these event types.
-- Join key: accountable_entity_id + accountable_entity_type only.
-- Dedup: latest recognition period per entity (start_date DESC).
-- -----------------------------------------------------------------------------
    rr_entity_latest AS (
SELECT
    accountable_entity_id,
    accountable_entity_type,
    monetary_components
FROM furbooks_evolve.revenue_recognitions
WHERE state NOT IN ('CANCELLED', 'INVALIDATED')
    QUALIFY ROW_NUMBER() OVER (
    PARTITION BY accountable_entity_id, accountable_entity_type
    ORDER BY start_date DESC
    ) = 1
    ),

-- -----------------------------------------------------------------------------
-- vas_entity_by_type: type-based pivot of VAS per (entity_id, entity_type)
-- across ALL user_action_types — used for TTO and Return segments where VAS is
-- entity-linked regardless of the triggering event type.
-- Same 5-group structure as vas_by_type; no user_action_type filter or grouping.
-- -----------------------------------------------------------------------------
    vas_entity_by_type AS (
SELECT
    entity_id,
    entity_type,
    MAX(CASE WHEN type = 'DELIVERY_CHARGE'
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2) END)                                        AS delivery_charge_amount,
    MAX(CASE WHEN type = 'DELIVERY_CHARGE'
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS delivery_charge_per_month,
    MAX(CASE WHEN type = 'AC_INSTALLATION_CHARGE'
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2) END)                                        AS ac_installation_amount,
    MAX(CASE WHEN type = 'AC_INSTALLATION_CHARGE'
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS ac_installation_per_month,
    MAX(CASE WHEN type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2) END)                                        AS flexi_cancellation_amount,
    MAX(CASE WHEN type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS flexi_cancellation_per_month,
    MAX(CASE WHEN type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2) END)                                        AS care_program_amount,
    MAX(CASE WHEN type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS care_program_per_month,
    MAX(CASE WHEN type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::NUMERIC(12,2) END)                                        AS swap_fee_amount,
    MAX(CASE WHEN type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
    THEN NULLIF(JSON_EXTRACT_PATH_TEXT(
    payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'
    ), '')::FLOAT / NULLIF(ROUND(DATEDIFF(day, start_date, end_date) / 30.4), 0) END)::NUMERIC(12,2) AS swap_fee_per_month
FROM order_management_systems_evolve.value_added_services
WHERE state <> 'CANCELLED'
GROUP BY entity_id, entity_type
    ),

-- -----------------------------------------------------------------------------
-- vas_furbooks_cte: VAS amounts from Furbooks revenue_recognitions
-- Source: furbooks_evolve.revenue_recognitions where accountable_entity_type = 'VALUE_ADDED_SERVICE'
-- Links to SMS VAS via accountable_entity_id = value_added_services.id
-- Amount from monetary_components.amount (Furbooks has priority over SMS)
-- Per-month calculated from recognition period (end_date - start_date)
-- -----------------------------------------------------------------------------
    vas_furbooks_cte AS (
SELECT
    vas_sms.entity_id,
    vas_sms.entity_type,
    vas_sms.type                                                          AS vas_type,
    COALESCE(
    NULLIF(JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'amount'), '')::NUMERIC(12,2),
    NULLIF(JSON_EXTRACT_PATH_TEXT(vas_sms.payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'), '')::NUMERIC(12,2)
    )                                                                     AS vas_amount,
    COALESCE(
    NULLIF(JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'amount'), '')::NUMERIC(12,2)
    / NULLIF(ROUND(DATEDIFF(day, rr.start_date, rr.end_date) / 30.4), 0),
    NULLIF(JSON_EXTRACT_PATH_TEXT(vas_sms.payment_details, 'payableAfterPaymentOffers', 'byCashPostTax'), '')::FLOAT
    / NULLIF(ROUND(DATEDIFF(day, vas_sms.start_date, vas_sms.end_date) / 30.4), 0)
    )::NUMERIC(12,2)                                                      AS vas_per_month
FROM order_management_systems_evolve.value_added_services vas_sms
    LEFT JOIN furbooks_evolve.revenue_recognitions rr
ON  rr.accountable_entity_id   = vas_sms.id
    AND rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
    AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')
WHERE vas_sms.state <> 'CANCELLED'
    ),

-- -----------------------------------------------------------------------------
-- vas_combined_by_type: type-based pivot combining Furbooks > SMS amounts
-- Same 5-group structure as vas_by_type but with Furbooks priority
-- -----------------------------------------------------------------------------
    vas_combined_by_type AS (
SELECT
    entity_id,
    entity_type,
    MAX(CASE WHEN vas_type = 'DELIVERY_CHARGE'
    THEN vas_amount END)                                              AS delivery_charge_amount,
    MAX(CASE WHEN vas_type = 'DELIVERY_CHARGE'
    THEN vas_per_month END)                                           AS delivery_charge_per_month,
    MAX(CASE WHEN vas_type = 'AC_INSTALLATION_CHARGE'
    THEN vas_amount END)                                              AS ac_installation_amount,
    MAX(CASE WHEN vas_type = 'AC_INSTALLATION_CHARGE'
    THEN vas_per_month END)                                           AS ac_installation_per_month,
    MAX(CASE WHEN vas_type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
    THEN vas_amount END)                                              AS flexi_cancellation_amount,
    MAX(CASE WHEN vas_type IN ('FLEXI_CANCELLATION', 'UNLMTD_FLEXI_CANCELLATION')
    THEN vas_per_month END)                                           AS flexi_cancellation_per_month,
    MAX(CASE WHEN vas_type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
    THEN vas_amount END)                                              AS care_program_amount,
    MAX(CASE WHEN vas_type IN ('FURLENCO_CARE_PROGRAM', 'UNLMTD_FURLENCO_CARE_PROGRAM')
    THEN vas_per_month END)                                           AS care_program_per_month,
    MAX(CASE WHEN vas_type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
    THEN vas_amount END)                                              AS swap_fee_amount,
    MAX(CASE WHEN vas_type IN ('REACTIVE_SWAP_FEE', 'UNLMTD_SWAP')
    THEN vas_per_month END)                                           AS swap_fee_per_month
FROM vas_furbooks_cte
GROUP BY entity_id, entity_type
    ),

-- -----------------------------------------------------------------------------
-- brpu_arpu_cte: BRPU and ARPU from Furbooks revenue_recognitions
-- BRPU = total order amount (sum of all items + attachments in order)
-- ARPU = item pretax amount / tenure
-- Source: Furbooks revenue_recognitions.monetary_components
-- Joins to items via external_reference_type = 'ORDER' and external_reference_id
-- -----------------------------------------------------------------------------
    brpu_arpu_cte AS (
SELECT
    it.id                                                                 AS entity_id,
    'ITEM'                                                                AS entity_type,
    it.order_id,
    -- ARPU from Furbooks: pretax amount / tenure at item level
    COALESCE(
    NULLIF(JSON_EXTRACT_PATH_TEXT(rr_item.monetary_components, 'taxableAmount'), '')::NUMERIC(12,2)
    / NULLIF(it.tenure_in_months, 0),
    NULLIF(JSON_EXTRACT_PATH_TEXT(it.pricing_details, 'payableAfterPaymentOffers', 'byCashPreTax'), '')::NUMERIC(12,2)
    / NULLIF(it.tenure_in_months, 0)
    )                                                                     AS arpu,
    -- BRPU from Furbooks: sum of taxableAmount for all items in order
    COALESCE(
    order_totals.brpu_furbooks,
    NULL  -- fallback TBD if needed
    )                                                                     AS brpu
FROM items_base it
    LEFT JOIN furbooks_evolve.revenue_recognitions rr_item
ON  rr_item.accountable_entity_id   = it.id
    AND rr_item.accountable_entity_type = 'ITEM'
    AND rr_item.external_reference_type = 'ORDER'
    AND rr_item.state NOT IN ('CANCELLED', 'INVALIDATED')
    LEFT JOIN (
    -- Subquery to get order-level BRPU (sum of all items in order)
    SELECT
    it2.order_id,
    SUM(NULLIF(JSON_EXTRACT_PATH_TEXT(rr2.monetary_components, 'taxableAmount'), '')::NUMERIC(12,2)) AS brpu_furbooks
    FROM items_base it2
    INNER JOIN furbooks_evolve.revenue_recognitions rr2
    ON  rr2.accountable_entity_id   = it2.id
    AND rr2.accountable_entity_type = 'ITEM'
    AND rr2.external_reference_type = 'ORDER'
    AND rr2.state NOT IN ('CANCELLED', 'INVALIDATED')
    GROUP BY it2.order_id
    ) order_totals ON order_totals.order_id = it.order_id
    QUALIFY ROW_NUMBER() OVER (PARTITION BY it.id ORDER BY rr_item.created_at DESC) = 1
    ),

-- =============================================================================
-- plan_cancel_counts: Pre-computed FULL/PARTIAL for Plan Cancellation (Seg 3)
-- Eliminates 4 correlated subqueries
-- =============================================================================
    plan_cancel_counts AS (
        SELECT
            pc.id AS plan_cancellation_id,
            pc.plan_id,
            CASE
                WHEN COUNT(DISTINCT CASE WHEN pci.state != 'CANCELLED' THEN pci.id END)
                     >= COUNT(DISTINCT ib.id)
                THEN 'FULL'
                ELSE 'PARTIAL'
            END AS cancel_type
        FROM order_management_systems_evolve.plan_cancellations pc
        INNER JOIN order_management_systems_evolve.plans pl ON pl.id = pc.plan_id
        LEFT JOIN order_management_systems_evolve.plan_cancellation_items pci
            ON pci.plan_cancellation_id = pc.id
        LEFT JOIN items_base ib ON ib.plan_id = pl.id
        GROUP BY pc.id, pc.plan_id
    )

-- =============================================================================
-- SELECT — UNION ALL of 6 lifecycle segments
-- =============================================================================


-- =============================================================================
-- SEGMENT 1: Acquisition — All verticals (orders.payment_details.id spine)
-- Covers Rental and UNLMTD — both flow through orders.payment_details.id.
-- Grain: one row per item per order per payment
-- ⚠️ BLOCKED: one payment → one order → N items. Confirm row grain with Akshay.
-- ⚠️ Dedup: NOT EXISTS scoped to transaction_type='Acquisition' — prevents
--    collision with Renewal rows sharing the same pay.id.
-- =============================================================================

SELECT

    -- Product / Entity
    'ITEM'::VARCHAR                                                           AS entity_type,
    it.id                                                                     AS entity_id,
    it.bundle_id                                                              AS bundle_id,
    COALESCE(bun_acq.name, it.name)                                          AS entity_name,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- User
    o.user_id                                                                 AS user_id,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'contactNo'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,  'contactNo')
    )                                                                         AS contact,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'name'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,  'name')
    )                                                                         AS user_name,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'emailId'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,  'emailId')
    )                                                                         AS email_id,
    pay.customer_identifier                                                   AS fur_id,

    -- Order
    it.order_id                                                               AS order_id,
    op_acq.order_plan                                                         AS order_plan,
    op_acq.code_1                                                             AS order_coupon,
    o.created_at::DATE                                                        AS order_date,
    it.activation_date                                                        AS activation_date,
    ot_acq.order_type                                                         AS order_type,
    ret_acq.return_request_date                                               AS return_request_date,
    it.pickup_date                                                            AS pickup_date,

    -- Revenue Loss
    DATEADD(day, 1, it.charged_till_date)                                    AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,      -- TODO: ask Akshay

    -- Return / Pickup
    ret_acq.return_type                                                       AS return_type,
    CASE WHEN it.pickup_date IS NULL THEN NULL ELSE ptc_acq.pickup_type END  AS pickup_type,

    -- Autopay
    CASE WHEN LOWER(it.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am_acq.id IS NOT NULL AND am_acq.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
        END                                                                       AS is_autopay_enabled,
    am_acq.created_at::DATE                                                   AS autopay_activation_date,
    am_acq.deactivated_at::DATE                                               AS autopay_deactivation_date,

    -- Discounts & Coupons
    NULL::VARCHAR(100)                                                        AS ufdiscount_config, -- TODO
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_acq.monetary_components, 'discounts', '0', 'amount'
           ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_acq.monetary_components, 'discounts', '0', 'code'),
            op_acq.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_acq.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op_acq.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_acq.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(it.tenure_in_months, 0),
            op_acq.code_1_discount / NULLIF(it.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    -- uf_plan: tenure in months format (e.g., '12M')
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_acq.monetary_components, 'tenure'),
            CAST(it.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    -- uf_discount_percentage: discount percentage from Furbooks
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_acq.monetary_components, 'discounts', '0', 'percentage'
           ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- Payment / Billing
    (pay.created_at + INTERVAL '330 minutes')                                AS payment_date,
    it.charged_till_date                                                      AS charge_till_date,
    NULL::DATE                                                                AS applicable_on,     -- N/A for acquisition

    -- Revenue Metrics (Furbooks > SMS)
    COALESCE(ba_acq.brpu, NULL)::NUMERIC(12,2)                                AS brpu,
    COALESCE(ba_acq.arpu, pay.amount)::NUMERIC(12,2)                          AS arpu,

    -- TTO
    rtp_acq.tto_amount                                                        AS tto_amount,
    NULL::VARCHAR(100)                                                        AS tto_coupon,         -- TODO: ask Akshay

    -- VAS (entity_id = it.id, entity_type = 'ITEM', user_action_type = 'CART_CHECKOUT')
    vas_acq.delivery_charge_amount                                            AS delivery_charge_amount,
    vas_acq.delivery_charge_per_month                                         AS delivery_charge_per_month,
    vas_acq.ac_installation_amount                                            AS ac_installation_amount,
    vas_acq.ac_installation_per_month                                         AS ac_installation_per_month,
    vas_acq.flexi_cancellation_amount                                         AS flexi_cancellation_amount,
    vas_acq.flexi_cancellation_per_month                                      AS flexi_cancellation_per_month,
    vas_acq.care_program_amount                                               AS care_program_amount,
    vas_acq.care_program_per_month                                            AS care_program_per_month,
    vas_acq.swap_fee_amount                                                   AS swap_fee_amount,
    vas_acq.swap_fee_per_month                                                AS swap_fee_per_month,

    -- Transaction
    'Acquisition'                                                             AS transaction_type,
    pay.id                                                                    AS transaction_id,
    NULL::VARCHAR(100)                                                        AS transaction_type_detail, -- TODO: not defined for acquisition

    -- Segmentation (from segmentation_evolve)
    seg_acq.segment_name                                                      AS acquisition_segment,
    seg_acq.segment_name                                                      AS segment_snapshot,
    it.vertical                                                               AS vertical,

    -- NPA
    CASE WHEN LOWER(it.currently_npa) = 'true' THEN TRUE ELSE FALSE END     AS status,

    -- Customer Type
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id         = o.user_id
          AND i2.activation_date <= (pay.created_at + INTERVAL '330 minutes')::DATE
          AND (i2.pickup_date IS NULL OR i2.pickup_date > (pay.created_at + INTERVAL '330 minutes')::DATE)
    )                                                                         AS cx_type,

    -- Audit
    GETDATE()                                                                 AS updated_at

FROM gringotts_evolve.Payments pay

    INNER JOIN order_management_systems_evolve.orders o
ON  NULLIF(JSON_EXTRACT_PATH_TEXT(o.payment_details, 'id'), '')::BIGINT = pay.id

    INNER JOIN items_base it
    ON  it.order_id = o.id

    LEFT JOIN order_management_systems_evolve.bundles bun_acq
    ON  bun_acq.id = it.bundle_id

    LEFT JOIN furbooks_evolve.revenue_recognitions rr_acq
    ON  rr_acq.external_reference_id   = o.id::VARCHAR                  -- ⚠️ type cast; verify ID column types match
    AND rr_acq.external_reference_type = 'ORDER'                        -- ⚠️ assumed external_reference_type value for acquisition
    AND rr_acq.accountable_entity_id   = it.id
    AND rr_acq.accountable_entity_type = 'ITEM'
    AND rr_acq.state NOT IN ('CANCELLED', 'INVALIDATED')

    LEFT JOIN latest_autopay am_acq
    ON  am_acq.user_id = o.user_id

    LEFT JOIN rtp_deduped rtp_acq
    ON  rtp_acq.item_id = it.id

    LEFT JOIN vas_by_type vas_acq
    ON  vas_acq.entity_id        = it.id
    AND vas_acq.entity_type      = 'ITEM'
    AND vas_acq.user_action_type = 'CART_CHECKOUT'

    LEFT JOIN return_cte ret_acq
    ON  ret_acq.item_id = it.id

    LEFT JOIN pickup_type_cte ptc_acq
    ON  ptc_acq.item_id = it.id

    LEFT JOIN order_plan_cte op_acq
    ON  op_acq.item_id = it.id

    LEFT JOIN order_type_cte ot_acq
    ON  ot_acq.item_id = it.id

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_acq
    ON  seg_acq.order_id = o.id

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_acq
    ON  ba_acq.entity_id = it.id

WHERE
    pay.status = 2
  AND (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'            -- ⚠️ parameterize in ETL
  AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'            -- ⚠️ parameterize in ETL


UNION ALL

-- =============================================================================
-- SEGMENT 2: Renewal (existing logic — spine + joins unchanged)
-- Change from v4: vas_ranked CTE now includes CART_CHECKOUT and SWAP action
-- types; the join here (rt.id) is unchanged and continues to match only
-- RENEWAL_TRANSACTION VAS records.
-- =============================================================================

SELECT

    -- -------------------------------------------------------------------------
    -- Product / Entity
    -- -------------------------------------------------------------------------
    r.entity_type                                                             AS entity_type,
    r.entity_id                                                               AS entity_id,
    -- bundle_id: for BUNDLE renewals = r.entity_id; for ITEM renewals = item's bundle_id
    CASE
        WHEN r.entity_type = 'BUNDLE' THEN r.entity_id
        ELSE it_entity.bundle_id
        END                                                                       AS bundle_id,
    -- entity_name: BUNDLE → bundles.name (direct join); ITEM → items.name
    COALESCE(bun.name, it_entity.name)                                        AS entity_name,
    -- base_price: items.pricing_details → basePrice (confirmed for ITEM path)
    -- NULL for BUNDLE renewals — source not confirmed
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it_entity.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- -------------------------------------------------------------------------
    -- User  [JSONB from items.user_details]
    -- -------------------------------------------------------------------------
    rt.user_id                                                                AS user_id,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'contactNo'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,         'contactNo')
    )                                                                         AS contact,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'name'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,         'name')
    )                                                                         AS user_name,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it_entity.user_details, 'emailId'),
            JSON_EXTRACT_PATH_TEXT(o.user_details,         'emailId')
    )                                                                         AS email_id,
    pay.customer_identifier                                                   AS fur_id,

    -- -------------------------------------------------------------------------
    -- Order
    -- -------------------------------------------------------------------------
    COALESCE(it_entity.order_id, bun.order_id)                               AS order_id,
    op.order_plan                                                             AS order_plan,
    op.code_1                                                                 AS order_coupon,
    o.created_at::DATE                                                        AS order_date,
    it_entity.activation_date                                                 AS activation_date,
    ot.order_type                                                             AS order_type,
    ret_cte.return_request_date                                               AS return_request_date,
    it_entity.pickup_date                                                     AS pickup_date,

    -- -------------------------------------------------------------------------
    -- Revenue Loss
    -- -------------------------------------------------------------------------
    DATEADD(day, 1, it_entity.charged_till_date)                             AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,    -- TODO: formula not defined — ask Akshay

    -- -------------------------------------------------------------------------
    -- Return / Pickup
    -- -------------------------------------------------------------------------
    ret_cte.return_type                                                       AS return_type,
    CASE
        WHEN it_entity.pickup_date IS NULL THEN NULL
        ELSE ptc.pickup_type
        END                                                                       AS pickup_type,

    -- -------------------------------------------------------------------------
    -- Autopay
    -- -------------------------------------------------------------------------
    CASE WHEN LOWER(it_entity.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am.id IS NOT NULL AND am.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
        END                                                                       AS is_autopay_enabled,
    am.created_at::DATE                                                       AS autopay_activation_date,
    am.deactivated_at::DATE                                                   AS autopay_deactivation_date,

    -- -------------------------------------------------------------------------
    -- Discounts & Coupons  [furbooks_evolve.revenue_recognitions]
    -- ⚠️ ufdiscount_amt: assumes index 0 = UF discount — verify with Akshay
    -- ⚠️ ufdiscount_config: source JSON path not confirmed — NULL until resolved
    -- ⚠️ renewal_discountfactor: source column not confirmed — NULL until resolved
    -- -------------------------------------------------------------------------
    NULL::VARCHAR(100)                                                        AS ufdiscount_config,  -- TODO: JSON path not confirmed — ask Akshay
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr.monetary_components, 'discounts', '0', 'amount'
           ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,     -- ⚠️ assumes index 0 is UF discount — verify with Akshay
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'discounts', '0', 'code'),
            op.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO: source column not confirmed — ask Akshay
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(r.tenure_in_months, 0),
            op.code_1_discount / NULLIF(r.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- -------------------------------------------------------------------------
    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    -- -------------------------------------------------------------------------
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr.monetary_components, 'tenure'),
            CAST(r.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr.monetary_components, 'discounts', '0', 'percentage'
           ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- -------------------------------------------------------------------------
    -- Payment / Billing
    -- -------------------------------------------------------------------------
    (pay.created_at + INTERVAL '330 minutes')                                AS payment_date,
    it_entity.charged_till_date                                              AS charge_till_date,
    r.applicable_on                                                           AS applicable_on,

    -- -------------------------------------------------------------------------
    -- Revenue Metrics (Furbooks > SMS)
    -- -------------------------------------------------------------------------
    COALESCE(ba_ren.brpu, NULL)::NUMERIC(12,2)                                AS brpu,
    COALESCE(ba_ren.arpu, pay.amount)::NUMERIC(12,2)                          AS arpu,

    -- -------------------------------------------------------------------------
    -- TTO
    -- -------------------------------------------------------------------------
    rtp.tto_amount                                                            AS tto_amount,
    NULL::VARCHAR(100)                                                        AS tto_coupon,  -- TODO: column not confirmed — ask Akshay

    -- -------------------------------------------------------------------------
    -- VAS (entity_id = r.entity_id, entity_type = r.entity_type, user_action_type = 'RENEWAL_TRANSACTION')
    -- -------------------------------------------------------------------------
    vas_ren.delivery_charge_amount                                            AS delivery_charge_amount,
    vas_ren.delivery_charge_per_month                                         AS delivery_charge_per_month,
    vas_ren.ac_installation_amount                                            AS ac_installation_amount,
    vas_ren.ac_installation_per_month                                         AS ac_installation_per_month,
    vas_ren.flexi_cancellation_amount                                         AS flexi_cancellation_amount,
    vas_ren.flexi_cancellation_per_month                                      AS flexi_cancellation_per_month,
    vas_ren.care_program_amount                                               AS care_program_amount,
    vas_ren.care_program_per_month                                            AS care_program_per_month,
    vas_ren.swap_fee_amount                                                   AS swap_fee_amount,
    vas_ren.swap_fee_per_month                                                AS swap_fee_per_month,

    -- -------------------------------------------------------------------------
    -- Transaction
    -- -------------------------------------------------------------------------
    'Renewal'                                                                 AS transaction_type,
    pay.id                                                                    AS transaction_id,
    r.type                                                                    AS transaction_type_detail,

    -- -------------------------------------------------------------------------
    -- Segmentation  [from segmentation_evolve]
    -- -------------------------------------------------------------------------
    seg_ren.segment_name                                                      AS acquisition_segment,
    seg_ren.segment_name                                                      AS segment_snapshot,
    rt.vertical                                                               AS vertical,

    -- -------------------------------------------------------------------------
    -- NPA Status
    -- -------------------------------------------------------------------------
    CASE
        WHEN r.entity_type = 'ITEM'           THEN CASE WHEN LOWER(it_entity.currently_npa) = 'true' THEN TRUE ELSE FALSE END
        WHEN r.entity_type = 'ATTACHMENT'     THEN CASE WHEN LOWER(att.currently_npa)       = 'true' THEN TRUE ELSE FALSE END
        WHEN r.entity_type = 'PLAN'           THEN CASE WHEN LOWER(pl.currently_npa)        = 'true' THEN TRUE ELSE FALSE END
        WHEN r.entity_type = 'BUNDLE'         THEN CASE WHEN LOWER(bun.currently_npa)       = 'true' THEN TRUE ELSE FALSE END
        WHEN r.entity_type = 'COMPOSITE_ITEM' THEN CASE WHEN LOWER(ci.currently_npa)        = 'true' THEN TRUE ELSE FALSE END
        ELSE FALSE
        END                                                                       AS status,

    -- -------------------------------------------------------------------------
    -- Customer Type
    -- -------------------------------------------------------------------------
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id        = rt.user_id
          AND i2.activation_date <= (pay.created_at + INTERVAL '330 minutes')::DATE
          AND (i2.pickup_date IS NULL OR i2.pickup_date > (pay.created_at + INTERVAL '330 minutes')::DATE)
    )                                                                         AS cx_type,

    -- -------------------------------------------------------------------------
    -- Audit
    -- -------------------------------------------------------------------------
    GETDATE()                                                                 AS updated_at

-- =============================================================================
-- FROM / JOIN — Renewal spine
-- =============================================================================

FROM gringotts_evolve.Payments pay

    INNER JOIN order_management_systems_evolve.renewal_transactions rt
ON rt.payment_id = pay.id

    INNER JOIN order_management_systems_evolve.renewals r
    ON r.renewal_transaction_id = rt.id

    LEFT JOIN order_management_systems_evolve.bundles bun
    ON  bun.id = r.entity_id
    AND r.entity_type = 'BUNDLE'

    LEFT JOIN items_base it_entity
    ON  it_entity.id = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN order_management_systems_evolve.orders o
    ON o.id = COALESCE(it_entity.order_id, bun.order_id)

    LEFT JOIN furbooks_evolve.revenue_recognitions rr
    ON  rr.external_reference_id    = r.id::VARCHAR                      -- FIX: Added type cast
    AND rr.external_reference_type  = 'RENEWAL'
    AND rr.accountable_entity_id    = r.entity_id                        -- FIX: Added accountable_entity_id condition
    AND rr.accountable_entity_type  = r.entity_type
    AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')

    LEFT JOIN latest_autopay am
    ON am.user_id = rt.user_id

    LEFT JOIN rtp_deduped rtp
    ON  rtp.item_id   = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN vas_by_type vas_ren
    ON  vas_ren.entity_id        = r.entity_id
    AND vas_ren.entity_type      = r.entity_type
    AND vas_ren.user_action_type = 'RENEWAL_TRANSACTION'

    LEFT JOIN return_cte ret_cte
    ON  ret_cte.item_id  = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN pickup_type_cte ptc
    ON  ptc.item_id  = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN order_plan_cte op
    ON  op.item_id   = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN order_type_cte ot
    ON  ot.item_id   = r.entity_id
    AND r.entity_type = 'ITEM'

    LEFT JOIN order_management_systems_evolve.attachments att
    ON  att.id        = r.entity_id
    AND r.entity_type = 'ATTACHMENT'

    LEFT JOIN order_management_systems_evolve.plans pl
    ON  pl.id         = r.entity_id
    AND r.entity_type = 'PLAN'

    LEFT JOIN order_management_systems_evolve.composite_items ci
    ON  ci.id         = r.entity_id
    AND r.entity_type = 'COMPOSITE_ITEM'

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_ren
    ON  seg_ren.order_id = COALESCE(it_entity.order_id, bun.order_id)

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_ren
    ON  ba_ren.entity_id = r.entity_id
    AND r.entity_type = 'ITEM'

WHERE
    pay.status = 2
  AND (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'            -- ⚠️ parameterize in ETL
  AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'            -- ⚠️ parameterize in ETL


UNION ALL

-- =============================================================================
-- SEGMENT 3: Plan Cancellation (UNLMTD only — plan_cancellations spine)
-- Grain: one row per item per plan cancellation event.
-- Applies only to UNLMTD vertical (plans).
-- transaction_id = plan_cancellations.id (NOT a Payments.id).
-- Similar to Return segment — no direct payment spine.
-- =============================================================================

SELECT

    -- Product / Entity
    'ITEM'::VARCHAR                                                           AS entity_type,
    it.id                                                                     AS entity_id,
    it.bundle_id                                                              AS bundle_id,
    COALESCE(bun_pc.name, it.name)                                           AS entity_name,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- User
    pl.user_id                                                                AS user_id,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'contactNo'),
            JSON_EXTRACT_PATH_TEXT(pc.user_details, 'contactNo'),
            JSON_EXTRACT_PATH_TEXT(pl.user_details, 'contactNo')
    )                                                                         AS contact,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'name'),
            JSON_EXTRACT_PATH_TEXT(pc.user_details, 'name'),
            JSON_EXTRACT_PATH_TEXT(pl.user_details, 'name')
    )                                                                         AS user_name,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details, 'emailId'),
            JSON_EXTRACT_PATH_TEXT(pc.user_details, 'emailId'),
            JSON_EXTRACT_PATH_TEXT(pl.user_details, 'emailId')
    )                                                                         AS email_id,
    JSON_EXTRACT_PATH_TEXT(pl.user_details, 'displayId')                     AS fur_id,

    -- Order
    it.order_id                                                               AS order_id,
    op_pc.order_plan                                                          AS order_plan,
    op_pc.code_1                                                              AS order_coupon,
    o_pc.created_at::DATE                                                     AS order_date,
    it.activation_date                                                        AS activation_date,
    'Plan Cancellation'                                                       AS order_type,        -- Fixed value for this segment
    pc.created_at::DATE                                                       AS return_request_date, -- cancellation request date
    it.pickup_date                                                            AS pickup_date,

    -- Revenue Loss (CTD + 1)
    DATEADD(day, 1, pl.charged_till_date)                                    AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,      -- TODO: ask Akshay

    -- Return / Pickup
    pcc.cancel_type                                                           AS return_type,
    CASE WHEN it.pickup_date IS NULL THEN NULL ELSE ptc_pc.pickup_type END   AS pickup_type,

    -- Autopay
    CASE WHEN LOWER(it.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am_pc.id IS NOT NULL AND am_pc.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
END                                                                       AS is_autopay_enabled,
    am_pc.created_at::DATE                                                    AS autopay_activation_date,
    am_pc.deactivated_at::DATE                                                AS autopay_deactivation_date,

    -- Discounts & Coupons
    NULL::VARCHAR(100)                                                        AS ufdiscount_config, -- TODO
    NULLIF(JSON_EXTRACT_PATH_TEXT(
        rr_pc.monetary_components, 'discounts', '0', 'amount'
    ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_pc.monetary_components, 'discounts', '0', 'code'),
            op_pc.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_pc.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op_pc.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_pc.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(pl.tenure_in_months, 0),
            op_pc.code_1_discount / NULLIF(pl.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    COALESCE(
        JSON_EXTRACT_PATH_TEXT(rr_pc.monetary_components, 'tenure'),
        CAST(pl.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
        rr_pc.monetary_components, 'discounts', '0', 'percentage'
    ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- Payment / Billing (no direct payment for plan cancellation)
    NULL::TIMESTAMP                                                           AS payment_date,      -- no payment
    pl.charged_till_date                                                      AS charge_till_date,
    NULL::DATE                                                                AS applicable_on,     -- N/A

    -- Revenue Metrics (Furbooks > SMS) — no payment for plan cancellation
    COALESCE(ba_pc.brpu, NULL)::NUMERIC(12,2)                                 AS brpu,
    COALESCE(ba_pc.arpu, NULL)::NUMERIC(12,2)                                 AS arpu,

    -- TTO
    NULL::NUMERIC(12,2)                                                       AS tto_amount,         -- N/A
    NULL::VARCHAR(100)                                                        AS tto_coupon,         -- N/A

    -- VAS (entity-level: all non-cancelled VAS for this item)
    vas_pc.delivery_charge_amount                                             AS delivery_charge_amount,
    vas_pc.delivery_charge_per_month                                          AS delivery_charge_per_month,
    vas_pc.ac_installation_amount                                             AS ac_installation_amount,
    vas_pc.ac_installation_per_month                                          AS ac_installation_per_month,
    vas_pc.flexi_cancellation_amount                                          AS flexi_cancellation_amount,
    vas_pc.flexi_cancellation_per_month                                       AS flexi_cancellation_per_month,
    vas_pc.care_program_amount                                                AS care_program_amount,
    vas_pc.care_program_per_month                                             AS care_program_per_month,
    vas_pc.swap_fee_amount                                                    AS swap_fee_amount,
    vas_pc.swap_fee_per_month                                                 AS swap_fee_per_month,

    -- Transaction
    'Plan Cancellation'                                                       AS transaction_type,
    pc.id                                                                     AS transaction_id,    -- plan_cancellations.id
    pcc.cancel_type                                                           AS transaction_type_detail,

    -- Segmentation
    seg_pc.segment_name                                                       AS acquisition_segment,
    seg_pc.segment_name                                                       AS segment_snapshot,
    'UNLMTD'                                                                  AS vertical,          -- Plan cancellation is UNLMTD only

    -- NPA
    CASE WHEN LOWER(it.currently_npa) = 'true' THEN TRUE ELSE FALSE END     AS status,

    -- Customer Type
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id         = pl.user_id
          AND i2.activation_date <= pc.created_at::DATE
          AND (i2.pickup_date IS NULL OR i2.pickup_date > pc.created_at::DATE)
    )                                                                         AS cx_type,

    -- Audit
    GETDATE()                                                                 AS updated_at

FROM order_management_systems_evolve.plan_cancellations pc

    INNER JOIN plan_cancel_counts pcc
        ON  pcc.plan_cancellation_id = pc.id

    INNER JOIN order_management_systems_evolve.plan_cancellation_items pci
        ON  pci.plan_cancellation_id = pc.id
        AND pci.state != 'CANCELLED'

    INNER JOIN items_base it
        ON  it.id = pci.item_id

    INNER JOIN order_management_systems_evolve.plans pl
        ON  pl.id = pc.plan_id

    LEFT JOIN order_management_systems_evolve.bundles bun_pc
        ON  bun_pc.id = it.bundle_id

    LEFT JOIN order_management_systems_evolve.orders o_pc
        ON  o_pc.id = it.order_id

    -- revenue_recognitions: join on entity (no external_reference_type for plan cancellation)
    LEFT JOIN rr_entity_latest rr_pc
        ON  rr_pc.accountable_entity_id   = it.id
        AND rr_pc.accountable_entity_type = 'ITEM'

    LEFT JOIN latest_autopay am_pc
        ON  am_pc.user_id = pl.user_id

    LEFT JOIN vas_combined_by_type vas_pc
        ON  vas_pc.entity_id   = it.id
        AND vas_pc.entity_type = 'ITEM'

    LEFT JOIN pickup_type_cte ptc_pc
        ON  ptc_pc.item_id = it.id

    LEFT JOIN order_plan_cte op_pc
        ON  op_pc.item_id = it.id

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_pc
        ON  seg_pc.order_id = it.order_id

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_pc
        ON  ba_pc.entity_id = it.id

WHERE
    pc.state NOT IN ('CANCELLED')
    AND (pc.created_at + INTERVAL '330 minutes') >= '2025-01-01'             -- ⚠️ parameterize in ETL
    AND (pc.created_at + INTERVAL '330 minutes') <  '2025-02-01'             -- ⚠️ parameterize in ETL


UNION ALL

-- =============================================================================
-- SEGMENT 4: Swap (swaps.payment_id spine)
-- Grain: one row per item (SWAP_IN + SWAP_OUT) per swap payment.
-- order_type from order_type_cte distinguishes 'Swap In' vs 'Swap Out'.
-- ⚠️ swap_items.swap_id column name assumed — verify with Akshay.
-- =============================================================================

SELECT

    -- Product / Entity
    'ITEM'::VARCHAR                                                           AS entity_type,
    it.id                                                                     AS entity_id,
    it.bundle_id                                                              AS bundle_id,
    COALESCE(bun_sw.name, it.name)                                           AS entity_name,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- User
    it.user_id                                                                AS user_id,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'contactNo')                     AS contact,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'name')                          AS user_name,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'emailId')                       AS email_id,
    pay.customer_identifier                                                   AS fur_id,

    -- Order
    it.order_id                                                               AS order_id,
    op_sw.order_plan                                                          AS order_plan,
    op_sw.code_1                                                              AS order_coupon,
    o_sw.created_at::DATE                                                     AS order_date,
    it.activation_date                                                        AS activation_date,
    ot_sw.order_type                                                          AS order_type,
    ret_sw.return_request_date                                                AS return_request_date,
    it.pickup_date                                                            AS pickup_date,

    -- Revenue Loss
    DATEADD(day, 1, it.charged_till_date)                                    AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,      -- TODO: ask Akshay

    -- Return / Pickup
    ret_sw.return_type                                                        AS return_type,
    CASE WHEN it.pickup_date IS NULL THEN NULL ELSE ptc_sw.pickup_type END   AS pickup_type,

    -- Autopay
    CASE WHEN LOWER(it.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am_sw.id IS NOT NULL AND am_sw.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
        END                                                                       AS is_autopay_enabled,
    am_sw.created_at::DATE                                                    AS autopay_activation_date,
    am_sw.deactivated_at::DATE                                                AS autopay_deactivation_date,

    -- Discounts & Coupons
    NULL::VARCHAR(100)                                                        AS ufdiscount_config, -- TODO
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_sw.monetary_components, 'discounts', '0', 'amount'
           ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_sw.monetary_components, 'discounts', '0', 'code'),
            op_sw.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_sw.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op_sw.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_sw.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(it.tenure_in_months, 0),
            op_sw.code_1_discount / NULLIF(it.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_sw.monetary_components, 'tenure'),
            CAST(it.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_sw.monetary_components, 'discounts', '0', 'percentage'
           ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- Payment / Billing
    (pay.created_at + INTERVAL '330 minutes')                                AS payment_date,
    it.charged_till_date                                                      AS charge_till_date,
    NULL::DATE                                                                AS applicable_on,     -- N/A for swap

    -- Revenue Metrics (Furbooks > SMS)
    COALESCE(ba_sw.brpu, NULL)::NUMERIC(12,2)                                 AS brpu,
    COALESCE(ba_sw.arpu, pay.amount)::NUMERIC(12,2)                           AS arpu,

    -- TTO
    NULL::NUMERIC(12,2)                                                       AS tto_amount,         -- N/A for swap
    NULL::VARCHAR(100)                                                        AS tto_coupon,         -- N/A for swap

    -- VAS (entity_id = it.id, entity_type = 'ITEM', user_action_type = 'SWAP')
    vas_sw.delivery_charge_amount                                             AS delivery_charge_amount,
    vas_sw.delivery_charge_per_month                                          AS delivery_charge_per_month,
    vas_sw.ac_installation_amount                                             AS ac_installation_amount,
    vas_sw.ac_installation_per_month                                          AS ac_installation_per_month,
    vas_sw.flexi_cancellation_amount                                          AS flexi_cancellation_amount,
    vas_sw.flexi_cancellation_per_month                                       AS flexi_cancellation_per_month,
    vas_sw.care_program_amount                                                AS care_program_amount,
    vas_sw.care_program_per_month                                             AS care_program_per_month,
    vas_sw.swap_fee_amount                                                    AS swap_fee_amount,
    vas_sw.swap_fee_per_month                                                 AS swap_fee_per_month,

    -- Transaction
    'Swap'                                                                    AS transaction_type,
    pay.id                                                                    AS transaction_id,
    NULL::VARCHAR(100)                                                        AS transaction_type_detail, -- TODO: swap sub-type not defined

    -- Segmentation (from segmentation_evolve)
    seg_sw.segment_name                                                       AS acquisition_segment,
    seg_sw.segment_name                                                       AS segment_snapshot,
    it.vertical                                                               AS vertical,

    -- NPA
    CASE WHEN LOWER(it.currently_npa) = 'true' THEN TRUE ELSE FALSE END     AS status,

    -- Customer Type
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id         = it.user_id
          AND i2.activation_date <= (pay.created_at + INTERVAL '330 minutes')::DATE
          AND (i2.pickup_date IS NULL OR i2.pickup_date > (pay.created_at + INTERVAL '330 minutes')::DATE)
    )                                                                         AS cx_type,

    -- Audit
    GETDATE()                                                                 AS updated_at

FROM gringotts_evolve.Payments pay

    INNER JOIN order_management_systems_evolve.swaps sw                      -- ⚠️ swaps schema not confirmed
ON  NULLIF(JSON_EXTRACT_PATH_TEXT(sw.payment_details, 'id'), '')::BIGINT = pay.id

    INNER JOIN order_management_systems_evolve.swap_items swi
    ON  swi.swap_id = sw.id                                              -- ⚠️ swap_items.swap_id column name assumed

    INNER JOIN items_base it
    ON  it.id    = swi.item_id

    LEFT JOIN order_management_systems_evolve.bundles bun_sw
    ON  bun_sw.id = it.bundle_id

    LEFT JOIN order_management_systems_evolve.orders o_sw
    ON  o_sw.id = it.order_id

    LEFT JOIN furbooks_evolve.revenue_recognitions rr_sw
    ON  rr_sw.external_reference_id   = sw.id::VARCHAR                  -- ⚠️ assumed external_reference_id for swap
    AND rr_sw.external_reference_type = 'SWAP'                          -- ⚠️ assumed
    AND rr_sw.accountable_entity_id   = it.id
    AND rr_sw.accountable_entity_type = 'ITEM'
    AND rr_sw.state NOT IN ('CANCELLED', 'INVALIDATED')

    LEFT JOIN latest_autopay am_sw
    ON  am_sw.user_id = it.user_id

    LEFT JOIN vas_by_type vas_sw
    ON  vas_sw.entity_id        = it.id
    AND vas_sw.entity_type      = 'ITEM'
    AND vas_sw.user_action_type = 'SWAP'

    LEFT JOIN return_cte ret_sw
    ON  ret_sw.item_id = it.id

    LEFT JOIN pickup_type_cte ptc_sw
    ON  ptc_sw.item_id = it.id

    LEFT JOIN order_plan_cte op_sw
    ON  op_sw.item_id = it.id

    LEFT JOIN order_type_cte ot_sw
    ON  ot_sw.item_id = it.id

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_sw
    ON  seg_sw.order_id = it.order_id

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_sw
    ON  ba_sw.entity_id = it.id

WHERE
    pay.status = 2
  AND (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'            -- ⚠️ parameterize in ETL
  AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'            -- ⚠️ parameterize in ETL


UNION ALL

-- =============================================================================
-- SEGMENT 5: TTO — Take The Order (rent_to_purchase_orders spine)
-- Grain: one row per item per TTO payment
-- ⚠️ rent_to_purchase_orders.payment_details.id assumed for payment linkage.
-- ⚠️ Fan-out: one TTO order can cover N items via rent_to_purchase_items.
-- =============================================================================

SELECT

    -- Product / Entity
    'ITEM'::VARCHAR                                                           AS entity_type,
    it.id                                                                     AS entity_id,
    it.bundle_id                                                              AS bundle_id,
    COALESCE(bun_tto.name, it.name)                                          AS entity_name,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- User
    it.user_id                                                                AS user_id,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'contactNo')                     AS contact,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'name')                          AS user_name,
    JSON_EXTRACT_PATH_TEXT(it.user_details, 'emailId')                       AS email_id,
    pay.customer_identifier                                                   AS fur_id,

    -- Order
    it.order_id                                                               AS order_id,
    op_tto.order_plan                                                         AS order_plan,
    op_tto.code_1                                                             AS order_coupon,
    o_tto.created_at::DATE                                                    AS order_date,
    it.activation_date                                                        AS activation_date,
    'TTO'                                                                     AS order_type,
    NULL::DATE                                                                AS return_request_date, -- N/A for TTO
    it.pickup_date                                                            AS pickup_date,

    -- Revenue Loss (TTO is an exit — CTD + 1)
    DATEADD(day, 1, it.charged_till_date)                                    AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,      -- TODO: ask Akshay

    -- Return / Pickup
    NULL::VARCHAR(10)                                                         AS return_type,       -- N/A for TTO
    CASE WHEN it.pickup_date IS NULL THEN NULL ELSE ptc_tto.pickup_type END  AS pickup_type,

    -- Autopay
    CASE WHEN LOWER(it.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am_tto.id IS NOT NULL AND am_tto.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
        END                                                                       AS is_autopay_enabled,
    am_tto.created_at::DATE                                                   AS autopay_activation_date,
    am_tto.deactivated_at::DATE                                               AS autopay_deactivation_date,

    -- Discounts & Coupons
    NULL::VARCHAR(100)                                                        AS ufdiscount_config, -- TODO
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_tto.monetary_components, 'discounts', '0', 'amount'
           ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_tto.monetary_components, 'discounts', '0', 'code'),
            op_tto.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_tto.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op_tto.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_tto.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(it.tenure_in_months, 0),
            op_tto.code_1_discount / NULLIF(it.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_tto.monetary_components, 'tenure'),
            CAST(it.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_tto.monetary_components, 'discounts', '0', 'percentage'
           ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- Payment / Billing
    (pay.created_at + INTERVAL '330 minutes')                                AS payment_date,
    it.charged_till_date                                                      AS charge_till_date,
    NULL::DATE                                                                AS applicable_on,     -- N/A for TTO

    -- Revenue Metrics (Furbooks > SMS)
    COALESCE(ba_tto.brpu, NULL)::NUMERIC(12,2)                                AS brpu,
    COALESCE(ba_tto.arpu, pay.amount)::NUMERIC(12,2)                          AS arpu,

    -- TTO amount from rtp_deduped CTE (deduplicated paid TTO per item)
    rtp_tto.tto_amount                                                        AS tto_amount,
    NULL::VARCHAR(100)                                                        AS tto_coupon,         -- TODO: ask Akshay

    -- VAS (entity-level: all non-cancelled VAS for this item regardless of event type)
    vas_tto.delivery_charge_amount                                            AS delivery_charge_amount,
    vas_tto.delivery_charge_per_month                                         AS delivery_charge_per_month,
    vas_tto.ac_installation_amount                                            AS ac_installation_amount,
    vas_tto.ac_installation_per_month                                         AS ac_installation_per_month,
    vas_tto.flexi_cancellation_amount                                         AS flexi_cancellation_amount,
    vas_tto.flexi_cancellation_per_month                                      AS flexi_cancellation_per_month,
    vas_tto.care_program_amount                                               AS care_program_amount,
    vas_tto.care_program_per_month                                            AS care_program_per_month,
    vas_tto.swap_fee_amount                                                   AS swap_fee_amount,
    vas_tto.swap_fee_per_month                                                AS swap_fee_per_month,

    -- Transaction
    'TTO'                                                                     AS transaction_type,
    pay.id                                                                    AS transaction_id,
    -- transaction_type_detail: FULL churn if user had no other active items at TTO date;
    -- PARTIAL if other items remained. Derived from fullorpartial_cte (exit_base logic).
    CASE fp_tto.new_upsell_by_return
        WHEN 'New'    THEN 'FULL'
        WHEN 'Upsell' THEN 'PARTIAL'
        END                                                                       AS transaction_type_detail,

    -- Segmentation (from segmentation_evolve)
    seg_tto.segment_name                                                      AS acquisition_segment,
    seg_tto.segment_name                                                      AS segment_snapshot,
    it.vertical                                                               AS vertical,

    -- NPA
    CASE WHEN LOWER(it.currently_npa) = 'true' THEN TRUE ELSE FALSE END     AS status,

    -- Customer Type
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id         = it.user_id
          AND i2.activation_date <= (pay.created_at + INTERVAL '330 minutes')::DATE
          AND (i2.pickup_date IS NULL OR i2.pickup_date > (pay.created_at + INTERVAL '330 minutes')::DATE)
    )                                                                         AS cx_type,

    -- Audit
    GETDATE()                                                                 AS updated_at

FROM gringotts_evolve.Payments pay

    INNER JOIN order_management_systems_evolve.rent_to_purchase_orders rpo
ON  NULLIF(JSON_EXTRACT_PATH_TEXT(rpo.payment_details, 'id'), '')::BIGINT = pay.id
    AND rpo.order_type  = 'TERMINATE_TO_OWN'

    INNER JOIN order_management_systems_evolve.rent_to_purchase_items rtp_i
    ON  rtp_i.rent_to_purchase_order_id = rpo.id

    INNER JOIN items_base it
    ON  it.id    = rtp_i.item_id

    LEFT JOIN order_management_systems_evolve.bundles bun_tto
    ON  bun_tto.id = it.bundle_id

    LEFT JOIN order_management_systems_evolve.orders o_tto
    ON  o_tto.id = it.order_id

    -- revenue_recognitions: no external_reference_type for TTO in Furbooks;
    -- join on entity only (latest valid recognition per item).
    LEFT JOIN rr_entity_latest rr_tto
    ON  rr_tto.accountable_entity_id   = it.id
    AND rr_tto.accountable_entity_type = 'ITEM'

    LEFT JOIN latest_autopay am_tto
    ON  am_tto.user_id = it.user_id

    LEFT JOIN rtp_deduped rtp_tto
    ON  rtp_tto.item_id = it.id

    LEFT JOIN vas_combined_by_type vas_tto
    ON  vas_tto.entity_id   = it.id
    AND vas_tto.entity_type = 'ITEM'

    LEFT JOIN pickup_type_cte ptc_tto
    ON  ptc_tto.item_id = it.id

    LEFT JOIN order_plan_cte op_tto
    ON  op_tto.item_id = it.id

    -- FULL/PARTIAL churn at TTO date via exit_base + fullorpartial_cte
    LEFT JOIN exit_base eb_exit_tto
    ON  eb_exit_tto.item_id               = it.id
    AND eb_exit_tto.exit_transaction_type = 'rent_to_purchase_item'
    LEFT JOIN fullorpartial_cte fp_tto
    ON  fp_tto.base_transaction_id   = eb_exit_tto.exit_transaction_id
    AND fp_tto.base_transaction_type = 'rent_to_purchase_item'

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_tto
    ON  seg_tto.order_id = it.order_id

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_tto
    ON  ba_tto.entity_id = it.id

WHERE
    pay.status = 2
  AND (pay.created_at + INTERVAL '330 minutes') >= '2025-01-01'            -- ⚠️ parameterize in ETL
  AND (pay.created_at + INTERVAL '330 minutes') <  '2025-02-01'            -- ⚠️ parameterize in ETL


UNION ALL

-- =============================================================================
-- SEGMENT 6: Return (no payment spine — returns.id as transaction_id)
-- Grain: one row per item per return event
-- transaction_id = ret.id (NOT a Payments.id) — scoped dedup guard required.
-- transaction_type_detail = 'FULL'/'PARTIAL' churn at return_request_date.
-- Fan-out: one return → N return_items; one row per item is the intended grain.
-- =============================================================================

SELECT

    -- Product / Entity
    'ITEM'::VARCHAR                                                           AS entity_type,
    it.id                                                                     AS entity_id,
    it.bundle_id                                                              AS bundle_id,
    COALESCE(bun_ret.name, it.name)                                          AS entity_name,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   it.pricing_details, 'basePrice'
           ), '')::NUMERIC(12,2)                                                     AS base_price,

    -- User
    it.user_id                                                                AS user_id,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details,  'contactNo'),
            JSON_EXTRACT_PATH_TEXT(ret.user_details, 'contactNo')
    )                                                                         AS contact,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details,  'name'),
            JSON_EXTRACT_PATH_TEXT(ret.user_details, 'name')
    )                                                                         AS user_name,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(it.user_details,  'emailId'),
            JSON_EXTRACT_PATH_TEXT(ret.user_details, 'emailId')
    )                                                                         AS email_id,
    JSON_EXTRACT_PATH_TEXT(ret.user_details, 'displayId')                    AS fur_id,

    -- Order
    it.order_id                                                               AS order_id,
    op_ret.order_plan                                                         AS order_plan,
    op_ret.code_1                                                             AS order_coupon,
    o_ret.created_at::DATE                                                    AS order_date,
    it.activation_date                                                        AS activation_date,
    ot_ret.order_type                                                         AS order_type,
    ret.created_at::DATE                                                      AS return_request_date, -- directly from return record
    it.pickup_date                                                            AS pickup_date,

    -- Revenue Loss (CTD + 1 — same logic as renewals)
    DATEADD(day, 1, it.charged_till_date)                                    AS revenue_loss_date,
    NULL::NUMERIC(12,2)                                                       AS revenue_loss,      -- TODO: ask Akshay

    -- Return / Pickup
    ret_item_cte.return_type                                                  AS return_type,
    CASE WHEN it.pickup_date IS NULL THEN NULL ELSE ptc_ret.pickup_type END  AS pickup_type,

    -- Autopay
    CASE WHEN LOWER(it.is_migrated_for_evolve) = 'true' THEN TRUE ELSE FALSE END AS is_migrated_for_evolve,
    CASE
        WHEN am_ret.id IS NOT NULL AND am_ret.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
        END                                                                       AS is_autopay_enabled,
    am_ret.created_at::DATE                                                   AS autopay_activation_date,
    am_ret.deactivated_at::DATE                                               AS autopay_deactivation_date,

    -- Discounts & Coupons
    NULL::VARCHAR(100)                                                        AS ufdiscount_config, -- TODO
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_ret.monetary_components, 'discounts', '0', 'amount'
           ), '')::NUMERIC(12,2)                                                     AS ufdiscount_amt,
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_ret.monetary_components, 'discounts', '0', 'code'),
            op_ret.code_1
    )                                                                         AS coupon,
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_ret.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2),
            op_ret.code_1_discount
    )                                                                         AS coupon_discount_amount,
    NULL::NUMERIC(12,2)                                                       AS renewal_discountfactor, -- TODO
    COALESCE(
            NULLIF(JSON_EXTRACT_PATH_TEXT(rr_ret.monetary_components, 'discounts', '0', 'amount'), '')::NUMERIC(12,2)
                / NULLIF(it.tenure_in_months, 0),
            op_ret.code_1_discount / NULLIF(it.tenure_in_months, 0)
    )                                                                         AS coupon_amount_per_month,

    -- Uf_Plan and Uf_discount_percentage (Furbooks > SMS)
    COALESCE(
            JSON_EXTRACT_PATH_TEXT(rr_ret.monetary_components, 'tenure'),
            CAST(it.tenure_in_months AS VARCHAR) || 'M'
    )                                                                         AS uf_plan,
    NULLIF(JSON_EXTRACT_PATH_TEXT(
                   rr_ret.monetary_components, 'discounts', '0', 'percentage'
           ), '')::NUMERIC(5,2)                                                      AS uf_discount_percentage,

    -- Payment / Billing (no payment for returns)
    NULL::TIMESTAMP                                                           AS payment_date,
    it.charged_till_date                                                      AS charge_till_date,
    NULL::DATE                                                                AS applicable_on,     -- N/A for return

    -- Revenue Metrics (Furbooks > SMS) — no payment for returns
    COALESCE(ba_ret.brpu, NULL)::NUMERIC(12,2)                                AS brpu,
    COALESCE(ba_ret.arpu, NULL)::NUMERIC(12,2)                                AS arpu,

    -- TTO
    NULL::NUMERIC(12,2)                                                       AS tto_amount,         -- N/A for return
    NULL::VARCHAR(100)                                                        AS tto_coupon,         -- N/A for return

    -- VAS (entity-level: all non-cancelled VAS for this item regardless of event type)
    vas_ret.delivery_charge_amount                                            AS delivery_charge_amount,
    vas_ret.delivery_charge_per_month                                         AS delivery_charge_per_month,
    vas_ret.ac_installation_amount                                            AS ac_installation_amount,
    vas_ret.ac_installation_per_month                                         AS ac_installation_per_month,
    vas_ret.flexi_cancellation_amount                                         AS flexi_cancellation_amount,
    vas_ret.flexi_cancellation_per_month                                      AS flexi_cancellation_per_month,
    vas_ret.care_program_amount                                               AS care_program_amount,
    vas_ret.care_program_per_month                                            AS care_program_per_month,
    vas_ret.swap_fee_amount                                                   AS swap_fee_amount,
    vas_ret.swap_fee_per_month                                                AS swap_fee_per_month,

    -- Transaction
    'Return'                                                                  AS transaction_type,
    ret.id                                                                    AS transaction_id,    -- ret.id (not a payment ID)
    -- transaction_type_detail: FULL churn if user had no other active items at return date;
    -- PARTIAL if other items remained. Based on return_placed_date, not pickup_date.
    CASE fp_ret.new_upsell_by_return
        WHEN 'New'    THEN 'FULL'
        WHEN 'Upsell' THEN 'PARTIAL'
        END                                                                       AS transaction_type_detail,

    -- Segmentation (from segmentation_evolve)
    seg_ret.segment_name                                                      AS acquisition_segment,
    seg_ret.segment_name                                                      AS segment_snapshot,
    it.vertical                                                               AS vertical,

    -- NPA
    CASE WHEN LOWER(it.currently_npa) = 'true' THEN TRUE ELSE FALSE END     AS status,

    -- Customer Type
    (
        SELECT MIN(i2.activation_date)
        FROM items_base i2
        WHERE i2.user_id         = it.user_id
          AND i2.activation_date <= ret.created_at::DATE
    AND (i2.pickup_date IS NULL OR i2.pickup_date > ret.created_at::DATE)
    )                                                                         AS cx_type,

    -- Audit
    GETDATE()                                                                 AS updated_at

FROM order_management_systems_evolve.returns ret

    INNER JOIN order_management_systems_evolve.return_items ri
ON  ri.return_id = ret.id
    AND ri.state    != 'CANCELLED'

    INNER JOIN items_base it
    ON  it.id = ri.item_id

    LEFT JOIN order_management_systems_evolve.bundles bun_ret
    ON  bun_ret.id = it.bundle_id

    LEFT JOIN order_management_systems_evolve.orders o_ret
    ON  o_ret.id = it.order_id

    -- return_cte: return_type (FULL/PARTIAL) per item based on order-level completeness
    LEFT JOIN return_cte ret_item_cte
    ON  ret_item_cte.item_id = it.id

    -- revenue_recognitions: no external_reference_type for Return in Furbooks;
    -- join on entity only (latest valid recognition per item).
    LEFT JOIN rr_entity_latest rr_ret
    ON  rr_ret.accountable_entity_id   = it.id
    AND rr_ret.accountable_entity_type = 'ITEM'

    LEFT JOIN latest_autopay am_ret
    ON  am_ret.user_id = it.user_id

    LEFT JOIN vas_combined_by_type vas_ret
    ON  vas_ret.entity_id   = it.id
    AND vas_ret.entity_type = 'ITEM'

    LEFT JOIN pickup_type_cte ptc_ret
    ON  ptc_ret.item_id = it.id

    LEFT JOIN order_plan_cte op_ret
    ON  op_ret.item_id = it.id

    LEFT JOIN order_type_cte ot_ret
    ON  ot_ret.item_id = it.id

    -- FULL/PARTIAL churn at return_request_date via exit_base + fullorpartial_cte
    LEFT JOIN exit_base eb_exit_ret
    ON  eb_exit_ret.item_id               = it.id
    AND eb_exit_ret.exit_transaction_type = 'return_item'
    LEFT JOIN fullorpartial_cte fp_ret
    ON  fp_ret.base_transaction_id   = eb_exit_ret.exit_transaction_id
    AND fp_ret.base_transaction_type = 'return_item'

    -- Segmentation from segmentation_evolve
    LEFT JOIN segmentation_cte seg_ret
    ON  seg_ret.order_id = it.order_id

    -- BRPU/ARPU from Furbooks
    LEFT JOIN brpu_arpu_cte ba_ret
    ON  ba_ret.entity_id = it.id

WHERE
    ret.state NOT IN ('CANCELLED')
  AND (ret.created_at + INTERVAL '330 minutes') >= '2025-01-01'            -- ⚠️ parameterize in ETL
  AND (ret.created_at + INTERVAL '330 minutes') <  '2025-02-01'            -- ⚠️ parameterize in ETL
;

