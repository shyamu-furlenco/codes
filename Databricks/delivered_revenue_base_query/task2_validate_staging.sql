-- ============================================================================
-- TASK 2: VALIDATE STAGING
-- ============================================================================
-- PURPOSE  : 4 automated checks before promotion. If any check fails,
--            RAISE_ERROR causes the Workflow task to fail and blocks
--            Task 3 (the swap) from running.
--
-- CHECKS   :
--   1. Empty check     — staging must have at least 1 row
--   2. Row count check — staging must have >= 90% of rows vs live table
--   3. Schema check    — all columns in live must exist in staging
--   4. Null check      — key business columns must not be entirely NULL
--
-- DEPENDS ON : task1_write_staging.sql
-- NEXT TASK  : task3_swap_and_cleanup.sql
-- ============================================================================


-- ----------------------------------------------------------------------------
-- CHECK 1: Staging must not be empty
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN COUNT(*) = 0
    THEN RAISE_ERROR('VALIDATION FAILED: Staging table is empty. Swap blocked.')
  END
FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging;


-- ----------------------------------------------------------------------------
-- FIRST-RUN BOOTSTRAP: if the live table does not exist yet, create it from
-- staging so Check 2, Check 3 and the audit log have a table to compare
-- against. No-op on every subsequent run (IF NOT EXISTS). Runs AFTER the
-- empty check so an empty staging can never become the live table.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS furlenco_analytics.materialized_tables.delivered_revenue_base_query
  DEEP CLONE furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging;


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
    (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging) AS staging_count,
    (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query)         AS live_count
);


-- ----------------------------------------------------------------------------
-- CHECK 3: Schema match — no columns should be missing from staging vs live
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
  FROM information_schema.columns
  WHERE table_catalog = 'furlenco_analytics'
    AND table_schema  = 'materialized_tables'
    AND table_name    = 'delivered_revenue_base_query'
  EXCEPT
  SELECT column_name
  FROM information_schema.columns
  WHERE table_catalog = 'furlenco_analytics'
    AND table_schema  = 'materialized_tables'
    AND table_name    = 'delivered_revenue_base_query_staging'
);


-- ----------------------------------------------------------------------------
-- CHECK 4: Key business columns must not be entirely NULL
-- ----------------------------------------------------------------------------
SELECT
  CASE
    WHEN fur_id_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: fur_id is entirely NULL in staging.')
    WHEN order_id_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: order_id is entirely NULL in staging.')
    WHEN accountable_entity_id_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: accountable_entity_id is entirely NULL in staging.')
    WHEN taxable_amount_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: taxable_amount is entirely NULL in staging.')
  END
FROM (
  SELECT
    COUNT(*)                                    AS total_rows,
    COUNT_IF(fur_id IS NULL)                    AS fur_id_nulls,
    COUNT_IF(order_id IS NULL)                  AS order_id_nulls,
    COUNT_IF(accountable_entity_id IS NULL)     AS accountable_entity_id_nulls,
    COUNT_IF(taxable_amount IS NULL)            AS taxable_amount_nulls
  FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging
);


-- ----------------------------------------------------------------------------
-- All checks passed — log staging stats for the Workflow run audit trail
-- ----------------------------------------------------------------------------
SELECT
  'VALIDATION PASSED'                                                                                      AS status,
  (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query_staging) AS staging_row_count,
  (SELECT COUNT(*) FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query)         AS live_row_count,
  current_timestamp()                                                                                       AS validated_at;
