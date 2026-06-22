-- ============================================================================
-- TASK 3: ATOMIC SWAP + CLEANUP
-- ============================================================================
-- PURPOSE  : Promotes the validated staging table to live using a 2-step
--            DROP + RENAME pattern. No backup is kept — validation in Task 2
--            is the sole quality gate before the swap.
--
-- STEPS    :
--   1. Drop the current live table (frees the name for the rename)
--   2. Rename staging → live (promotes staging to live instantly)
--   3. Stamp table properties with refresh metadata
--   4. OPTIMIZE + ZORDER for downstream query performance
--
-- NOTE     : RENAME in Delta Lake is metadata-only (near-instant).
--
-- DEPENDS ON : task2_validate_staging.sql (set as dependency in Workflow)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- STEP 1: Drop the current live table to free the name for RENAME
-- Safe to drop because:
--   a) Task 2 validation has already confirmed staging is good
--   b) Consumers using a view (finance_fin_metrics_vw) see no downtime
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS
  furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics;

-- finance_fin_metrics
-- materialized_tables
-- ----------------------------------------------------------------------------
-- STEP 2: Promote staging to live
-- RENAME is metadata-only in Delta — completes in milliseconds
-- ----------------------------------------------------------------------------
ALTER TABLE furlenco_analytics.materialized_tables.finance_fin_metrics_staging
  RENAME TO furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics;


-- ----------------------------------------------------------------------------
-- STEP 3: Stamp refresh metadata on the live table
-- EXECUTE IMMEDIATE is required because SET TBLPROPERTIES does not accept
-- function calls like current_timestamp() directly in Databricks.
-- Check freshness anytime with:
--   SHOW TBLPROPERTIES furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics;
-- ----------------------------------------------------------------------------
EXECUTE IMMEDIATE
  CONCAT(
    "ALTER TABLE furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics SET TBLPROPERTIES (",
    "'last_refreshed_at' = '", string(current_timestamp()), "', ",
    "'refresh_type' = 'full_refresh', ",
    "'refresh_schedule' = 'every_4_hours')"
  );


-- ----------------------------------------------------------------------------
-- STEP 4: Optimize the live table for downstream query performance
-- ZORDER co-locates data by the most commonly filtered/joined columns.
-- Columns chosen based on Finance team's most frequent WHERE/GROUP BY patterns
-- (acquisition type, entity state, city, delivery date, product entity type).
-- ----------------------------------------------------------------------------
OPTIMIZE furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics
  ZORDER BY (acquisition_type, current_entity_state, city, product_entity_type, delivery_date);


-- ----------------------------------------------------------------------------
-- Final confirmation — output appears in the Workflow run log
-- ----------------------------------------------------------------------------
SELECT
  'SWAP SUCCESSFUL'       AS status,
  COUNT(*)                AS live_row_count,
  MIN(delivery_date)      AS earliest_delivery,
  MAX(delivery_date)      AS latest_delivery,
  current_timestamp()     AS swapped_at
FROM furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics;
