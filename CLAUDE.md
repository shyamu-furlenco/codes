# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Repository Overview

This mono-repo contains Furlenco's analytics, data tooling, and backend service exploration across two core systems:

- **SMS** (`order_management_systems_evolve`) — subscription lifecycle: orders, deliveries, renewals, returns, swaps, MTPs
- **Furbooks** (`furbooks_evolve`) — double-entry accounting: invoice cycles, revenue recognitions, outstandings, ledgers

Data flows: SMS → Kafka → Furbooks (async; Furbooks lags SMS by hours). Both systems live on Redshift (`almighty-evolve`) and Databricks (Delta Lake, `silver` catalog).

---

## Key Directories

| Directory | Purpose |
|---|---|
| `mcp-databricks-server/` | Python MCP server exposing Databricks SQL + Jobs API to Claude |
| `sms_bridge/` | SQL reconciliation scripts + Streamlit MoM comparison dashboard |
| `furbooks automation/` | Large SQL workbooks automating Furbooks ledger reconciliation |
| `furbooks/Revenue forcasting/` | Python ML forecasting package (MLflow + Delta output) |
| `Projects/furbooks/` | Furbooks Java service source (Maven) |
| `Projects/sms/` | SMS Java service source (Maven) |
| `renewal_ledger/` | NPA bucket classification SQL and ledger reconciliation; has its own `renewal_ledger/CLAUDE.md` |
| `p360 codes/` | P360 ERP batch processing system — Redshift stored procedures, staging tables, outbox pattern, Slack notifier Lambda; full execution order in `p360_original_reversal_approach/docs/EXECUTION_ORDER.md` |
| `redshift_databricks_mig/` | SQL migration scripts translating Redshift queries to Databricks/Spark SQL |
| `Databricks/` | DataGrip/IntelliJ IDE project config (no executable code) |
| `Hunting/` | Ad-hoc SQL queries and analysis scratch files |
| `Projects/DATA_DICTIONARY.md` | Authoritative table/column reference for SMS and Furbooks schemas |
| `furbooks automation/REVENUE_BRIDGE_COMPONENTS.md` | Full spec for all 21+ revenue bridge components (opening, churn, MTP, TTO, swaps, VAS, etc.) |

---

## Running Components

### MCP Databricks Server (`mcp-databricks-server/`)
```bash
cd mcp-databricks-server
source .venv/bin/activate
python main.py                                           # start MCP server (stdio transport)
npx @modelcontextprotocol/inspector python3 main.py     # inspect via browser UI
python test_connection.py                               # verify Databricks connectivity
```
Requires `.env` with `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, `DATABRICKS_HTTP_PATH`.

### Streamlit Dashboard (`sms_bridge/comparison_app/`)
```bash
cd sms_bridge/comparison_app
pip install -r requirements.txt
streamlit run app.py
```
Requires `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, `DATABRICKS_HTTP_PATH` in env or `.env`.

### Revenue Forecasting (`furbooks/Revenue forcasting/`)
Runs as a Databricks job. Local development uses MLflow. Entry point is `src/pipelines/forecast_pipeline.py`.

### P360 Batch Runner (`p360 codes/p360_original_reversal_approach/`)
Runs against Redshift. Three-step pattern per batch cycle:
```sql
-- 1. Refresh staging from source
-- Execute: p360_staging_refresh.sql

-- 2. Preview → then Commit
-- Set :run_mode = 'PREVIEW', :submission_date = CURRENT_DATE
-- Set :run_mode = 'COMMIT', :submission_date = CURRENT_DATE

-- Automated (stored procedure):
CALL sp_p360_batch_runner();

-- Force-commit a SKIPPED batch:
CALL sp_p360_batch_force_commit('B_YYYYMMDD_NNN');
```
Initial setup order: `01_setup.sql` → `02_state_init.sql` → `03_staging_refresh.sql` → `04_batch_runner.sql`. Full file manifest in `docs/EXECUTION_ORDER.md`.

### Java Services (`Projects/furbooks/`, `Projects/sms/`)
```bash
./mvnw test                              # run all tests
./mvnw test -Dtest=ClassName#methodName  # run a single test
./mvnw package -DskipTests              # build without tests
```

---

## Authorized Permissions

### Database Connections
Pre-authorized without per-command confirmation:
- Install Python packages for database drivers (`psycopg2-binary`, `redshift-connector`, etc.)
- Connect and run SELECT queries against any provided connection string
- Run multiple bash commands in sequence for database work

### Known Endpoints (Pre-Approved)
- `almighty-evolve-gold.cu7ssmcznz75.ap-south-1.redshift.amazonaws.com:5439` — Furlenco Redshift analytics cluster (user: `analytics_usr`, db: `almighty-evolve`)
- Databricks workspace `dbc-c35c1c4c-58ed.cloud.databricks.com` — via MCP `databricks-sql` tools

### Redshift Direct Connection (psycopg2)
The `mcp__redshift__query` MCP tool has an SSL misconfiguration and fails consistently. Use `psycopg2-binary` (pre-installed) directly:
```python
import psycopg2
conn = psycopg2.connect(
    host="almighty-evolve-gold.cu7ssmcznz75.ap-south-1.redshift.amazonaws.com",
    port=5439, user="analytics_usr",
    password="<see ~/.claude/.mcp.json redshift entry>",
    dbname="almighty-evolve", sslmode="require"
)
```
Credentials (password) live in `~/.claude/.mcp.json` under the `redshift` server's postgresql:// connection string.

---

## Databricks Rules

### Write Path Restriction (HARD)
All Databricks **read** operations are unrestricted. Any write/create/modify/delete/drop operation **must target `/Users/shyamu.yadav@furlenco.com/`** only. If no target is specified, default to that path. If a path outside it is requested, stop and confirm before proceeding.

### MCP `run_sql_query` — Read-Only Contract
Before executing via `run_sql_query`, verify the statement is SELECT / SHOW / DESCRIBE / EXPLAIN. For INSERT, UPDATE, DELETE, MERGE, DROP, TRUNCATE, ALTER, CREATE, or any DDL — show the full statement and ask "This is a write/DDL operation. Confirm to proceed?" Each write needs its own fresh confirmation.

### Databricks SQL vs Redshift Differences
- `QUALIFY` works natively with window functions (no subquery workaround needed)
- `LATERAL VIEW EXPLODE` has Spark-style semantics
- Use `silver` as default catalog; blocked catalogs: `bronze`, `gold`, `default`, `information_schema`
- Prefer `DESCRIBE TABLE EXTENDED` and `SHOW PARTITIONS` over `SELECT *` for schema exploration
- Default `LIMIT 100` on exploratory SELECTs unless clearly aggregate

---

## Primary Schemas
1. **`furbooks_evolve`** — revenue_recognitions, invoice_cycles, invoice_schedules, outstandings, ledgers, accounts
2. **`order_management_systems_evolve`** — orders, items, plans, attachments, returns, return_items, events
3. **`analytics`** — denormalized reporting tables and views

Full schema reference: `Projects/DATA_DICTIONARY.md`

**Furlenco services index** (all GitHub repos, service map, integration diagram): `.claude/furlenco-services-index.md`
GitHub org for all production services: **Kieraya** (https://github.com/Kieraya)

---

## Business Domain: SMS Core Concepts

**Entity hierarchy:** `plan` → `order` → `bundle` → `item` / `attachment`

**Item lifecycle:** `TO_BE_FULFILLED` → `FULFILLMENT_IN_PROGRESS` → `DELIVERED` → `ACTIVATED` → `RENEWAL_OVERDUE` → `RETURNED/PICKED_UP`

**Key date fields on items/plans:**
- `tenure_start_date` / `tenure_end_date` — contractual window
- `charged_till_date` — billing watermark; billing resumes from here
- `activation_date` — when item was activated post-delivery
- `renewal_overdue_cycle_start_date` — when overdue period began

**Join keys across systems:** `fur_id` (customer), `accountable_entity_id` + `accountable_entity_type` (entity reference in Furbooks)

**NPA (Non-Performing Asset):** Classification logic joins `provisional_invoice_cycles` → `revenue_recognitions` → SMS `items`/`attachments`. Tracked via `plans.currently_npa` and `plans.manually_marked_as_npa`.

---

## Business Domain: Revenue Bridge Components

Defined in `furbooks automation/REVENUE_BRIDGE_COMPONENTS.md`. Components flow as:

```
Opening Revenue (S1.1 normal + S1.2 MTP)
  - MTP Adjustment      → = Adjusted Opening
  + New Deliveries / Upsells
  - Partial Pickups / Full Pickups
  - TTO Partial / TTO Full
  - Swapped Out + Swapped In
  - Current Month MTP + Penalty +/- Plan Transition +/- Discount Change
  = Closing Revenue

Gap = Next Month Opening - This Month Closing  ≈ 0
```

Churn is identified via **two conditions**: (1) RR cycle present in month M but absent in M+1, AND (2) return confirmed in `return_items.state = 'COMPLETED'`. Partial vs Full churn depends on whether the customer has any remaining M+1 RR cycles.

---

## Performance & Efficiency — TOP PRIORITY

**Applies to ALL code: SQL (Redshift/Databricks), Python, PySpark. This is the highest-priority constraint when writing or reviewing any code.**

- Push filters as early as possible — WHERE/partition/state filters go in the first CTE, never late in the pipeline
- Avoid full-table scans: always filter on partition columns (date, city, state) before joining
- Joins: smaller/filtered table on the right; validate cardinality before joining to avoid fan-out
- Prefer set-based operations and aggregations over row-by-row logic (no cursors, no Python loops over query results)
- `APPROXIMATE COUNT(DISTINCT x)` for large-scale cardinality; exact only when correctness is strictly required
- Python/PySpark: prefer vectorised ops (pandas/numpy/Spark native) over `.apply()` or `iterrows()`
- Spark: broadcast small tables (`broadcast(df)`); avoid `collect()` on large datasets; partition by date or entity
- Always state time complexity (O(n), O(n log n), etc.) when proposing non-trivial logic
- When two approaches exist, pick the more efficient one and explicitly note the tradeoff

---

## SQL Rules (Universal)

- `deleted_at IS NULL` on `revenue_recognitions` and `invoice_cycles` — ALWAYS
- Monetary JSON extraction: `json_extract_path_text(mc, 'taxableAmount')::FLOAT` — always with `COALESCE(..., '0')`
- Qualify all columns with table alias; use explicit JOINs and CTEs (never nested subqueries)
- No `FILTER` clause → use `CASE WHEN` | No `BETWEEN` for dates → use `>=` and `<`
- No `SELECT *` | No `ILIKE` on SUPER columns (cast to VARCHAR first)
- Booleans are VARCHAR: `WHERE is_active = 'true'`
- UTC → IST: `CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', timestamp_column)`
- Tax: CGST+SGST (intra-state) OR IGST (inter-state) — NEVER sum all three
- Outstandings: use `total_amount` NUMERIC directly (not JSON)
- `GROUP BY` over `DISTINCT` | `APPROXIMATE COUNT(DISTINCT x)` for dashboards

**State filters:**

| Context | Filter |
|---|---|
| Revenue | `state IN ('PROCESSED', 'FUTURE')` + `deleted_at IS NULL` |
| Billing | `state IN ('INVOICED', 'READY_TO_BE_INVOICED')` + `deleted_at IS NULL` |
| Outstandings | `state = 'TO_BE_SETTLED'` |
| Active subs | `state IN ('ACTIVE', 'RENEWAL_OVERDUE')` |

**Common pitfalls:** Fan-out on joins (check cardinality) | Return cancellation parallel cycles (don't double-count) | `invoice_cycles` ≠ `revenue_recognitions` | `invoiceable_group_id` ≠ customer | ONESHOT recognition | `is_migrated` filter | UTC vs IST | Furbooks lags SMS by hours
