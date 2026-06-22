-- ============================================================================
-- ONE-TIME SETUP
-- ============================================================================
-- PURPOSE  : Creates a stable view that all downstream consumers (dashboards,
--            reports, ad-hoc queries) must use instead of querying the raw
--            table directly.
--
-- WHY      : Task 3 drops and recreates the live table on every refresh run.
--            Any query hitting the raw table during that window gets a
--            "Table not found" error. A view always resolves to whatever
--            table the name currently points to, making the swap completely
--            invisible to consumers.
--
--
-- RUN      : Execute once manually before the first Workflow run.
--            Never put this inside the Workflow — it only needs to run once.
-- ============================================================================

CREATE OR REPLACE VIEW furlenco_gold.analytics.financial_metrics_finance_unified_analytics;
AS 
SELECT * FROM furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics;

