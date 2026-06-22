-- ============================================================================
-- TASK 3: ATOMIC SWAP + CLEANUP (ZERO-DOWNTIME)
-- ============================================================================
-- PURPOSE  : Promotes validated staging to live WITHOUT any window where the
--            live table is missing. CREATE OR REPLACE ... DEEP CLONE is a
--            single atomic Delta commit: readers querying the table (or the
--            gold view) during the swap see the previous snapshot until the
--            commit lands, then the new data. The table is never dropped.
--
-- STEPS    :
--   1. OPTIMIZE + ZORDER the staging table (clone copies optimized files)
--   2. Atomically replace live with a deep clone of staging
--   3. Stamp table properties with refresh metadata
--   4. Drop the staging table (cleanup only — live is independent of it)
--
-- DEPENDS ON : task2_validate_staging.sql
-- ============================================================================


-- ----------------------------------------------------------------------------
-- STEP 1: Optimize staging BEFORE the swap
-- ZORDER here (not on live) so the clone copies already-optimized files and
-- the live table is never rewritten post-swap.
-- ----------------------------------------------------------------------------
OPTIMIZE furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging
  ZORDER BY (acquisition_type, accountable_entity_type, start_date);


-- ----------------------------------------------------------------------------
-- STEP 2: Atomic replace — live table stays queryable throughout
-- DEEP CLONE copies staging's data files into the live table's location in a
-- single transactional commit. No DROP, no RENAME, no availability gap:
-- concurrent readers get the old version until the commit, never an error.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE furlenco_analytics.materialized_tables.delivered_revenue_base_query
  DEEP CLONE furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging;


-- ----------------------------------------------------------------------------
-- STEP 3: Stamp refresh metadata on the live table
-- EXECUTE IMMEDIATE is required because SET TBLPROPERTIES does not accept
-- function calls like current_timestamp() directly in Databricks.
-- ----------------------------------------------------------------------------
EXECUTE IMMEDIATE
  CONCAT(
    "ALTER TABLE furlenco_analytics.materialized_tables.delivered_revenue_base_query SET TBLPROPERTIES (",
    "'last_refreshed_at' = '", string(current_timestamp()), "', ",
    "'refresh_type' = 'full_refresh', ",
    "'refresh_schedule' = 'configured_in_workflow')"
  );


-- ----------------------------------------------------------------------------
-- STEP 4: Drop staging — pure cleanup
-- The live table owns its own copy of the data after DEEP CLONE, so dropping
-- staging cannot affect live queries.
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging;


-- ----------------------------------------------------------------------------
-- Final confirmation — output appears in the Workflow run log
-- ----------------------------------------------------------------------------
SELECT
  'SWAP SUCCESSFUL'       AS status,
  COUNT(*)                AS live_row_count,
  current_timestamp()     AS swapped_at
FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query;
