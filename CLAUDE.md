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
| `renewal_ledger/` | NPA bucket classification SQL and ledger reconciliation |
| `Playground/` | Ad-hoc SQL queries and analysis scratch files |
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
