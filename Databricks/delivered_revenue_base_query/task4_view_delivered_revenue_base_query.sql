-- ============================================================================
-- TASK 4: ONE-TIME GOLD VIEW SETUP
-- ============================================================================
-- PURPOSE  : Creates a stable gold view in furlenco_gold.analytics so that
--            downstream consumers never point directly at the materialized table
--            (which is dropped and renamed on every refresh cycle).
--
-- EXECUTION: Run ONCE manually before the first Workflow run.
--            Do NOT add this to the Databricks Workflow.
-- ============================================================================

CREATE OR REPLACE VIEW furlenco_gold.analytics.delivered_revenue_base_query
AS SELECT * FROM furlenco_analytics.materialized_tables.delivered_revenue_base_query;
