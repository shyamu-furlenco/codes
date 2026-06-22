# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Repository Purpose

SQL-only data pipeline that computes financial metrics for Furlenco on Databricks. Two parallel pipelines exist for the **Finance** and **Growth** teams, each structured identically under `finance/` and `Growth/` respectively.

---

## Pipeline Architecture (3-Task Staging Pattern)

Every pipeline follows a fixed 4-task chain executed via a Databricks Workflow on a `0 */4 * * *` schedule:

| Task | File | Purpose |
|---|---|---|
| 1 | `task1_write_staging.sql` | Full refresh into a `_staging` table |
| 2 | `task2_validate_staging.sql` | 4-point quality gate; blocks Task 3 on failure |
| 3 | `task3_swap_and_cleanup.sql` | Atomic DROP + RENAME staging → live; OPTIMIZE + ZORDER |
| 4 | `task4_view_*.sql` | One-time setup of a stable view for downstream consumers |

**Why the view (Task 4)?** The DROP+RENAME in Task 3 would break any query pointing directly at the table. All downstream consumers must use the gold view, never the materialized table directly.

**Task 2 validation checks (same in both pipelines):**
1. Empty check — staging must have ≥1 row
2. Row count regression — staging must be ≥90% of current live row count
3. Schema drift — all columns in the live table must exist in staging
4. Null check — key columns (order_id, item_id, fur_id, Ebvmr_pre_tax) must not be entirely NULL

---

## Table Naming Conventions

| Layer | Finance | Growth |
|---|---|---|
| Staging | `furlenco_analytics.materialized_tables.finance_fin_metrics_staging` | `furlenco_analytics.materialized_tables.fin_metric_query_growth_staging` |
| Live | `furlenco_analytics.materialized_tables.financial_metrics_finance_unified_analytics` | `furlenco_analytics.materialized_tables.fin_metric_query_growth` |
| Gold View | `furlenco_gold.analytics.financial_metrics_finance_unified_analytics` | `furlenco_gold.analytics.fin_metric_table_growth` |

Dynamic snapshot tables (ad-hoc scripts) follow: `analytics.{TableName}_{MonthName}1_{YYYY}` (e.g. `analytics.Fb_Revenue_Snapshotted_October1_2024`).

---

## Key Source Catalogs

- `furlenco_silver.order_management_systems_evolve` — orders, items, plans, deliveries, returns
- `furlenco_silver.furbooks_evolve` — revenue recognitions, invoice cycles
- `furlenco_silver.plutus_evolve` / `wmsl_evolve` / `wms_evolve` — pricing, warehouse, assets
- `lenco_unlimited.Subscription_Sales` + `pandora_evolve.subscription_plan_cycles` — unlimited subscription plans
- `panem_evolve.Cities` — city reference

---

## SQL Patterns in This Repo

- **Recursive CTE** for SKU hierarchy traversal (product composition/parent-child relationships)
- **DENSE_RANK** for acquisition type flagging (New vs Upsell)
- **JSON/Variant parsing**: `get_json_object()` for nested fields; `:offersSnapshot[0]:code` dotted notation for variant arrays
- **IST conversion**: `+ INTERVAL 330 MINUTES` or `from_utc_timestamp()`
- **ZORDER columns** in Task 3: `(acquisition_type, current_entity_state, city, product_entity_type, delivery_date)`

---

## Execution

There are no local run commands — all SQL executes on Databricks via the MCP `databricks-sql` tools or directly in the Databricks Workflow UI. To test a query locally, use `mcp__databricks-sql__run_sql` (read-only; SELECT/SHOW/DESCRIBE only — see parent CLAUDE.md for write-path rules).

The `finance/validation/` subdirectory is the working directory for validation-related development work.
