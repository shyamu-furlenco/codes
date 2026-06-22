-- Databricks notebook source
-- ============================================================================
-- PIPELINE  : order_level_view  (single-notebook, 4 blocks)
-- SOURCE    : Redshift proc Order_level_view_proc() — Unified_Analytics/order_level_view.sql
-- GOLD VIEW : furlenco_gold.analytics.order_level_view
-- SCHEDULE  : configure in Databricks Workflow (suggested: 0 */4 * * *)
--
-- BLOCK 1 — write staging (full refresh; live table untouched on failure)
-- BLOCK 2 — validate staging (4 checks + first-run bootstrap; RAISE_ERROR blocks Block 3)
-- BLOCK 3 — zero-downtime swap (OPTIMIZE staging → DEEP CLONE replace live → cleanup)
-- BLOCK 4 — gold view (one-time setup; safe to re-run)
--
-- ============================================================================
-- MIGRATED: Redshift proc Order_level_view_proc() → Databricks SQL
-- Source  : Unified_Analytics/order_level_view.sql (analytics.order_level_view)
-- [MIGRATED] json_extract_path_text(VARIANT,...) → variant colon paths (col:a.b::TYPE)
-- [MIGRATED] ::float → ::DOUBLE
-- [MIGRATED] (end_date - start_date) date arithmetic → DATEDIFF(day, start, end)
-- [MIGRATED] misplaced Redshift "exclude col" → * EXCEPT (col)
-- [MIGRATED] current_timestamp → current_timestamp() + INTERVAL '330 MINUTES' (IST)
-- [MIGRATED] alias "at" (attachments) → "att" (reserved-word safety)
-- [TABLE] order_management_systems_evolve.* → furlenco_silver.order_management_systems_evolve.*
-- [TABLE] furbooks_evolve.revenue_recognitions → furlenco_silver.furbooks_evolve.revenue_recognitions
-- [RULE]  rr.deleted_at IS NULL added on every revenue_recognitions join (CLAUDE.md)
-- ============================================================================
-- ============================================================================
-- BLOCK 1 — WRITE STAGING
-- ============================================================================

CREATE OR REPLACE TABLE furlenco_analytics.materialized_tables.order_level_view_staging AS
--------------------------------------------------------------------------------------------------
-- New/Upsell Flag tagging
--------------------------------------------------------------------------------------------------
WITH base_all_items AS (

  SELECT
    items.id AS item_id,
    items.order_id,
    items.user_details:displayId::STRING AS fur_Id,                         -- [MIGRATED] json_extract_path_text → variant path
    items.user_id,
    items.activation_date,
    items.created_at AS item_created_at,
    items.state AS item_current_state, -- Actual state of the item
    MIN(CASE WHEN return_items.state <> 'CANCELLED' THEN return_items.created_at END) AS actual_return_date,
    MIN(CASE WHEN rtp_orders.state NOT IN ('CANCELLED') THEN rtp_orders.created_at END) AS actual_rtp_date
  FROM
    furlenco_silver.order_management_systems_evolve.items AS items
  LEFT JOIN
    furlenco_silver.order_management_systems_evolve.return_items AS return_items
    ON items.id = return_items.item_id
    AND return_items.state <> 'CANCELLED'
  LEFT JOIN
    furlenco_silver.order_management_systems_evolve.rent_to_purchase_items AS rtp_items
    ON items.id = rtp_items.item_id
  LEFT JOIN
    furlenco_silver.order_management_systems_evolve.rent_to_purchase_orders AS rtp_orders
    ON rtp_items.rent_to_purchase_order_id = rtp_orders.id
    AND rtp_orders.state NOT IN ('CANCELLED')
  WHERE
    items.vertical = 'FURLENCO_RENTAL'

  GROUP BY
    items.id, items.order_id,
    items.user_details:displayId::STRING,
    items.user_id, items.activation_date,
    items.created_at, items.state -- Include item's own state
),

non_cancelled_order_properties AS (
  SELECT
    user_id,
    order_id,
    MAX(COALESCE(actual_return_date, actual_rtp_date)) AS order_actual_termination_date
  FROM base_all_items
  WHERE item_current_state NOT IN ('CANCELLED')
  GROUP BY user_id, order_id
),

items_with_derived_params AS (
  -- For EVERY item (cancelled or not), calculate its 'New'/'Upsell'
  -- based on the history of NON-CANCELLED orders and items.
  SELECT
    bai.item_id,
    bai.order_id,
    bai.fur_Id,
    bai.user_id,
    bai.activation_date,
    bai.item_created_at,
    bai.item_current_state,
    COALESCE(bai.actual_return_date, bai.actual_rtp_date) AS item_actual_termination_date,

    -- is_first_wave_nc_order: 1 if this item's order is effectively the first in the non-cancelled sequence for the user.
    CASE
      WHEN NOT EXISTS (
        SELECT 1
        FROM base_all_items prev_orders_check
        WHERE prev_orders_check.user_id = bai.user_id
          AND prev_orders_check.order_id < bai.order_id -- Strictly preceding orders
          AND prev_orders_check.item_current_state NOT IN ('CANCELLED') -- That were not cancelled
      ) THEN 1
      ELSE 0 -- Not the first effective non-cancelled order wave
    END AS is_first_wave_nc_order,

    -- max_prev_nc_order_termination_date: Max termination date from any PRECEDING NON-CANCELLED ORDER.
    (
      SELECT MAX(ncop.order_actual_termination_date)
      FROM non_cancelled_order_properties ncop
      WHERE ncop.user_id = bai.user_id
        AND ncop.order_id < bai.order_id -- Preceding orders that were themselves non-cancelled
    ) AS max_prev_nc_order_termination_date,

    -- has_active_items_in_prev_nc_orders: Checks for any non-terminated items
    -- within PRECEDING orders that had at least one non-cancelled item.
    CASE
      WHEN EXISTS (
        SELECT 1
        FROM base_all_items prev_items -- Iterate through all items in preceding orders
        WHERE prev_items.user_id = bai.user_id
          AND prev_items.order_id < bai.order_id -- From strictly preceding orders
          AND prev_items.item_current_state NOT IN ('CANCELLED') -- The item itself must be non-cancelled
          AND COALESCE(prev_items.actual_return_date, prev_items.actual_rtp_date) IS NULL -- And it's not terminated
      ) THEN 1
      ELSE 0
    END AS has_active_items_in_prev_nc_orders

  FROM
    base_all_items bai
)

, output AS (
-- Final SELECT to apply the 'New'/'Upsell' logic
SELECT DISTINCT
  iwdp.fur_Id,
  iwdp.order_id,
  iwdp.item_id,
  iwdp.activation_date,
  iwdp.item_created_at,
  iwdp.item_actual_termination_date AS termination_date, -- This item's own actual termination date
  iwdp.item_current_state,
  ord.state AS order_state,

  CASE
    WHEN (
      (iwdp.item_created_at > iwdp.max_prev_nc_order_termination_date AND iwdp.max_prev_nc_order_termination_date IS NOT NULL AND iwdp.has_active_items_in_prev_nc_orders = 0)
      OR iwdp.is_first_wave_nc_order = 1 -- If it's the first effective non-cancelled order wave
    )
    THEN 'New'
    ELSE 'Upsell'
  END AS acquisition_type

FROM items_with_derived_params iwdp
JOIN furlenco_silver.order_management_systems_evolve.orders AS ord
ON iwdp.order_id = ord.id
WHERE 1=1
    -- and fur_id = 'FUR14677250953'

)
 ,upsell_new AS (
 SELECT DISTINCT
    fur_id, order_id, item_created_at AS order_created_date, acquisition_type
FROM
    output
)

--------------------------------------------------------------------------------------------------
-- item and attachments
--------------------------------------------------------------------------------------------------
,entities AS (
  SELECT
      it.id AS entity_id,
      'ITEM' AS accountable_entity_type,
      it.name AS entity_name,
      it.order_id,
      it.state AS entity_state,
      it.activation_date,
      it.delivery_date,
      it.pickup_date,
      it.vertical,
      it.selected_fulfillment_date,
      it.payment_details:payableAfterPaymentOffers.byCashPreTax::DOUBLE / NULLIF(it.tenure_in_months::DOUBLE, 0) AS taxableAmount, -- [MIGRATED]
      DATE(it.created_at + INTERVAL '330 MINUTES') AS entity_created_at,
      it.user_id
  FROM furlenco_silver.order_management_systems_evolve.items it

  UNION ALL

  SELECT
      att.id AS entity_id,
      'ATTACHMENT' AS accountable_entity_type,
      att.name AS entity_name,
      att.order_id,
      att.state AS entity_state,
      att.activation_date,
      att.delivery_date,
      att.pickup_date,
      att.vertical,
      att.selected_fulfillment_date,
      att.payment_details:payableAfterPaymentOffers.byCashPreTax::DOUBLE / NULLIF(att.tenure_in_months::DOUBLE, 0) AS taxableAmount, -- [MIGRATED]
      DATE(att.created_at + INTERVAL '330 MINUTES') AS entity_created_at,
      att.user_id
  FROM furlenco_silver.order_management_systems_evolve.attachments att   -- [MIGRATED] alias at → att

),

joined AS (
  SELECT
      e.* EXCEPT (taxableAmount),                                        -- [MIGRATED] Redshift "exclude e.taxableAmount"
      ord.plan_id,
      ord.display_id AS order_display_id,
      ord.state AS order_state,
      ord.created_at + INTERVAL '330 MINUTES' AS ord_created_at,
      ord.user_id AS order_user_id,                                      -- [MIGRATED] aliased to avoid duplicate user_id column
      ord.user_details:displayId::STRING AS fur_id,                      -- [MIGRATED]
      sa.city,
      rr.start_date,
      rr.end_date,
      rr.state AS rr_state,
      CASE WHEN e.accountable_entity_type = 'ITEM'       THEN COALESCE(rr.monetary_components:taxableAmount::DOUBLE, e.taxableAmount)
           WHEN e.accountable_entity_type = 'ATTACHMENT' THEN COALESCE(rr.monetary_components:taxableAmount::DOUBLE, e.taxableAmount) END AS taxableAmount, -- [MIGRATED]

      DENSE_RANK() OVER (PARTITION BY e.entity_id, e.accountable_entity_type ORDER BY rr.start_date) AS rn
  FROM entities e
  JOIN furlenco_silver.order_management_systems_evolve.orders ord ON e.order_id = ord.id
  LEFT JOIN furlenco_silver.order_management_systems_evolve.snapshotted_addresses sa ON sa.id = ord.snapshotted_delivery_address_id
  LEFT JOIN furlenco_silver.furbooks_evolve.revenue_recognitions rr
    ON rr.accountable_entity_id = e.entity_id
    AND rr.accountable_entity_type = e.accountable_entity_type
    AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')
    AND rr.deleted_at IS NULL                                            -- [RULE] mandatory on revenue_recognitions
  WHERE 1=1
    AND e.vertical = 'FURLENCO_RENTAL'

)

,relevant_transitions AS (
  SELECT entity_id, entity_type, from_state, to_state
  FROM furlenco_silver.order_management_systems_evolve.state_transitions
  WHERE entity_type = 'ORDER'
    AND ((from_state = 'AWAITING_PAYMENT' AND to_state = 'CANCELLED'))
)
, enrichment_transition AS (
SELECT DISTINCT
      st.entity_id AS order_id, st.enrichments AS enrichment
    FROM
      furlenco_silver.order_management_systems_evolve.state_transitions AS st
    WHERE 1=1
    AND
      st.entity_type = 'ORDER' AND to_state = 'CANCELLED'
)

--------------------------------------------------------------------------------------------------
-- item and attachment's VAS
--------------------------------------------------------------------------------------------------

,vas_base AS (
SELECT *
FROM (
 SELECT
  vas.id,
  vas.entity_id,
  vas.entity_type,
  vas.user_action_type,
  vas.state,
  vas.name,
  vas.type,
  i.user_details:displayId::STRING AS fur_id,                            -- [MIGRATED]
  vas.start_date,
  vas.end_date,
  ROUND(DATEDIFF(day, vas.start_date, vas.end_date) / 30.45) AS tenures, -- [MIGRATED] date subtraction → DATEDIFF
  vas.created_at,
  i.order_id
FROM furlenco_silver.order_management_systems_evolve.value_added_services AS vas
JOIN furlenco_silver.order_management_systems_evolve.items i
  ON i.id = vas.entity_id
WHERE vas.entity_type = 'ITEM'
  AND vas.state NOT IN ('CANCELLED')


UNION ALL

SELECT
  vas.id,
  vas.entity_id,
  vas.entity_type,
  vas.user_action_type,
  vas.state,
  vas.name,
  vas.type,
  a.user_details:displayId::STRING AS fur_id,                            -- [MIGRATED]
  vas.start_date,
  vas.end_date,
  ROUND(DATEDIFF(day, vas.start_date, vas.end_date) / 30.45) AS tenures, -- [MIGRATED]
  vas.created_at,
  a.order_id
FROM furlenco_silver.order_management_systems_evolve.value_added_services AS vas
JOIN furlenco_silver.order_management_systems_evolve.attachments a
  ON a.id = vas.entity_id
WHERE vas.entity_type = 'ATTACHMENT'
  AND vas.state NOT IN ('CANCELLED')


) AS final


)
, vas AS (
SELECT
    v.id AS vas_id, v.state AS vas_state, v.order_id, v.entity_id, v.entity_type, v.start_date AS activation_date, v.fur_id, v.start_date, v.end_date,
    v.created_at + INTERVAL '330 MINUTES' AS vas_created_at,
    rr.monetary_components:tax.total::DOUBLE AS total_tax,               -- [MIGRATED]
    rr.monetary_components:taxableAmount::DOUBLE AS taxable_Amount,      -- [MIGRATED]

    CASE WHEN v.type IN ('DELIVERY_CHARGE', 'FLEXI_CANCELLATION', 'AC_INSTALLATION_CHARGE', 'UNLMTD_FLEXI_CANCELLATION') THEN rr.monetary_components:taxableAmount::DOUBLE
    ELSE rr.monetary_components:taxableAmount::DOUBLE / NULLIF(v.tenures::DOUBLE, 0) END AS splitted_,
    rr.monetary_components:taxableAmount::DOUBLE / NULLIF(v.tenures::DOUBLE, 0) AS splitted_taxableAmount,

    rr.vertical                                                          -- vertical resolves from revenue_recognitions

FROM
    vas_base AS v
JOIN furlenco_silver.furbooks_evolve.revenue_recognitions AS rr
ON rr.accountable_entity_id = v.id AND rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
AND v.user_action_type = 'CART_CHECKOUT'
AND rr.deleted_at IS NULL                                                -- [RULE] mandatory on revenue_recognitions
WHERE rr.vertical = 'FURLENCO_RENTAL'
)

,final_vas AS (
SELECT DISTINCT v.*, ups.acquisition_type, o.state AS order_state, o.created_at + INTERVAL '330 MINUTES' AS ord_created_at
FROM vas AS v
JOIN upsell_new AS ups
ON ups.order_id = v.order_id
JOIN furlenco_silver.order_management_systems_evolve.orders AS o
ON o.id = v.order_id
GROUP BY ALL
)
--------------------------------------------------------------------------------------------------
-- Final
--------------------------------------------------------------------------------------------------
,final_base AS (
	SELECT DISTINCT jn.* EXCEPT (rn)                                       -- [MIGRATED] Redshift "exclude jn.rn"
    , CASE WHEN st.to_state = 'CANCELLED' THEN 'early_order_cancellation_flag' END AS flg, ups.acquisition_type, TRIM(BOTH '{"}' FROM et.enrichment) AS enrichment
FROM joined AS jn
LEFT JOIN
    relevant_transitions AS st
ON st.entity_id = jn.order_id
LEFT JOIN upsell_new AS ups
ON ups.order_id = jn.order_id
LEFT JOIN enrichment_transition AS et
ON et.order_id = jn.order_id
WHERE jn.rn = 1

)

, final_out AS (
    SELECT
        entity_id,
        accountable_entity_type,
        order_id,
        order_state,
        ord_created_at,
        entity_state,
        activation_date,
        vertical,
        entity_created_at,
        fur_id,
        taxableamount,

        acquisition_type
    FROM
        final_base

    UNION ALL

    SELECT
        vas_id,
        'VALUE_ADDED_SERVICES' AS accountable_entity_type,
        order_id,
        order_state,
        ord_created_at,
        vas_state,
        activation_date,
        vertical,
        vas_created_at,
        fur_id,

        splitted_taxableAmount AS taxableamount,
        acquisition_type
    FROM
        final_vas
)
SELECT
    entity_id,
    accountable_entity_type,
    order_id,
    order_state,
    ord_created_at,
    entity_state,
    activation_date,
    vertical,
    entity_created_at,
    fur_id,
    taxableamount,
    acquisition_type,
    current_timestamp() + INTERVAL '330 MINUTES' AS refreshed_at          -- [MIGRATED] IST
FROM
    final_out;

-- COMMAND ----------

-- ============================================================================
-- BLOCK 2 — VALIDATE STAGING (4 checks; any failure raises and stops the run)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- CHECK 1: Staging must not be empty
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN COUNT(*) = 0
    THEN RAISE_ERROR('VALIDATION FAILED: Staging table is empty. Swap blocked.')
  END
FROM furlenco_analytics.materialized_tables.order_level_view_staging;

-- FIRST-RUN BOOTSTRAP: if the live table does not exist yet, create it from
-- staging so Check 2, Check 3 and the audit log have a table to compare
-- against. No-op on every subsequent run (IF NOT EXISTS). Runs after the
-- empty check so an empty staging can never become the live table.
CREATE TABLE IF NOT EXISTS furlenco_analytics.materialized_tables.order_level_view
  DEEP CLONE furlenco_analytics.materialized_tables.order_level_view_staging;

-- ----------------------------------------------------------------------------
-- CHECK 2: Staging row count must be >= 90% of live table row count
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN staging_count < (live_count * 0.90)
    THEN RAISE_ERROR(
      CONCAT(
        'VALIDATION FAILED: Row count check failed. ',
        'Staging rows: ', CAST(staging_count AS STRING),
        ' | Live rows: ',  CAST(live_count    AS STRING),
        ' | Threshold (90%): ', CAST(CAST(live_count * 0.90 AS BIGINT) AS STRING),
        '. Swap blocked.'
      )
    )
  END
FROM (
  SELECT
    (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.order_level_view_staging) AS staging_count,
    (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.order_level_view)    AS live_count
);

-- ----------------------------------------------------------------------------
-- CHECK 3: Schema match — no live columns may be missing from staging
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN COUNT(*) > 0
    THEN RAISE_ERROR(
      CONCAT(
        'VALIDATION FAILED: Schema mismatch detected. ',
        'Columns in live but missing from staging: ',
        ARRAY_JOIN(COLLECT_LIST(column_name), ', '),
        '. Swap blocked.'
      )
    )
  END
FROM (
  SELECT column_name
  FROM furlenco_analytics.information_schema.columns
  WHERE table_catalog = 'furlenco_analytics'
    AND table_schema  = 'materialized_tables'
    AND table_name    = 'order_level_view'
  EXCEPT
  SELECT column_name
  FROM furlenco_analytics.information_schema.columns
  WHERE table_catalog = 'furlenco_analytics'
    AND table_schema  = 'materialized_tables'
    AND table_name    = 'order_level_view_staging'
);

-- ----------------------------------------------------------------------------
-- CHECK 4: Key business columns must not be entirely NULL
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN fur_id_nulls        = total_rows THEN RAISE_ERROR('VALIDATION FAILED: fur_id is entirely NULL in staging.')
    WHEN order_id_nulls      = total_rows THEN RAISE_ERROR('VALIDATION FAILED: order_id is entirely NULL in staging.')
    WHEN entity_id_nulls     = total_rows THEN RAISE_ERROR('VALIDATION FAILED: entity_id is entirely NULL in staging.')
    WHEN taxableamount_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: taxableamount is entirely NULL in staging.')
  END
FROM (
  SELECT
    COUNT(*)                            AS total_rows,
    COUNT_IF(fur_id IS NULL)            AS fur_id_nulls,
    COUNT_IF(order_id IS NULL)          AS order_id_nulls,
    COUNT_IF(entity_id IS NULL)         AS entity_id_nulls,
    COUNT_IF(taxableamount IS NULL)     AS taxableamount_nulls
  FROM furlenco_analytics.materialized_tables.order_level_view_staging
);

-- ----------------------------------------------------------------------------
-- All checks passed — audit log for the Workflow run
-- ----------------------------------------------------------------------------
SELECT
  'VALIDATION PASSED'                                  AS status,
  (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.order_level_view_staging)                   AS staging_row_count,
  (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.order_level_view)                      AS live_row_count,
  current_timestamp() + INTERVAL '330 MINUTES'         AS validated_at_ist;

-- COMMAND ----------

-- ============================================================================
-- BLOCK 3 — ZERO-DOWNTIME SWAP + CLEANUP
-- ============================================================================

-- ----------------------------------------------------------------------------
-- STEP 1: Optimize staging BEFORE the swap so the clone copies
-- already-optimized files and live is never rewritten post-swap.
-- ----------------------------------------------------------------------------
OPTIMIZE furlenco_analytics.materialized_tables.order_level_view_staging
  ZORDER BY (acquisition_type, accountable_entity_type, entity_state);

-- ----------------------------------------------------------------------------
-- STEP 2: Atomic replace — live table stays queryable throughout.
-- DEEP CLONE is a single transactional commit: no DROP, no RENAME,
-- no availability gap. Concurrent readers see the old snapshot until
-- the commit lands, never an error.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE furlenco_analytics.materialized_tables.order_level_view
  DEEP CLONE furlenco_analytics.materialized_tables.order_level_view_staging;

-- ----------------------------------------------------------------------------
-- STEP 3: Stamp refresh metadata (IST). EXECUTE IMMEDIATE is required because
-- SET TBLPROPERTIES does not accept function calls directly.
-- ----------------------------------------------------------------------------
EXECUTE IMMEDIATE
  CONCAT(
    "ALTER TABLE furlenco_analytics.materialized_tables.order_level_view SET TBLPROPERTIES (",
    "'last_refreshed_at_ist' = '", string(current_timestamp() + INTERVAL '330 MINUTES'), "', ",
    "'refresh_type' = 'full_refresh', ",
    "'refresh_schedule' = 'configured_in_workflow')"
  );

-- ----------------------------------------------------------------------------
-- STEP 4: Drop staging — pure cleanup. Live owns its own copy after DEEP CLONE.
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS furlenco_analytics.materialized_tables.order_level_view_staging;

-- ----------------------------------------------------------------------------
-- Final confirmation — appears in the Workflow run log
-- ----------------------------------------------------------------------------
SELECT
  'SWAP SUCCESSFUL'                              AS status,
  COUNT(*)                                       AS live_row_count,
  current_timestamp() + INTERVAL '330 MINUTES'   AS swapped_at_ist
FROM furlenco_analytics.materialized_tables.order_level_view;

-- COMMAND ----------

-- ============================================================================
-- BLOCK 4 — GOLD VIEW (one-time setup; idempotent, safe to re-run)
-- Downstream consumers must query the gold view, never the materialized table.
-- ============================================================================

CREATE OR REPLACE VIEW furlenco_gold.analytics.order_level_view
AS SELECT
    entity_id,
    accountable_entity_type,
    order_id,
    order_state,
    ord_created_at,
    entity_state,
    activation_date,
    vertical,
    entity_created_at,
    fur_id,
    taxableamount,
    acquisition_type,
    refreshed_at
FROM furlenco_analytics.materialized_tables.order_level_view;
