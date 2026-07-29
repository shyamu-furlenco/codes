---
name: databricks-sql-pipeline
description: >
  End-to-end Databricks SQL toolkit, two tracks selected in Phase 0:
  (1) MIGRATE — rewrite a Redshift query, stored procedure, scheduled job, or CREATE TABLE DDL into Databricks SQL, with MCP table auto-discovery, 4-layer validation, Workflow YAML, notebooks, and Delta DDL + optional data migration.
  (2) PIPELINE — turn a Databricks SQL query into a full staging pipeline (write → validate → atomic swap → gold view), multi-file or single-notebook, then create the gold view via MCP.
  Tracks run independently or chained (migrate, then build a pipeline from the result).
  TRIGGER when the user pastes a Redshift query, asks to convert a stored procedure or job, migrate a CREATE TABLE schema, or says "create a flow", "schedule this query", "build a pipeline", "create a gold view", "make this a Databricks workflow", or "notebook pipeline".
  NO HARDCODING: every catalog, schema, table, gold-view, path, and cron value comes from the user; the only fixed constant is the timezone — always India/IST.
---

# Databricks SQL Pipeline

A single skill covering two tracks: **MIGRATE** (Redshift → Databricks) and **PIPELINE** (Databricks
SQL → scheduled staging pipeline + gold view). Decide the track in Phase 0 before doing anything else.

---

## Section 0 — Conventions

### MCP tools (dual-environment)

This skill runs in two environments. Detect which Databricks MCP tools are available and use those:

| Role | Claude Desktop (connector) | Claude Code (existing setup) |
|---|---|---|
| **Read-only** (SELECT / SHOW / DESCRIBE / EXPLAIN) | `mcp__claude_ai_Claude_Databricks_MCP_Connector__execute_sql_read_only` | `mcp__databricks-sql__run_sql` |
| **Write-capable** (CREATE / INSERT / ALTER / DROP / MERGE — DDL/DML) | `mcp__claude_ai_Claude_Databricks_MCP_Connector__execute_sql` | `mcp__databricks-sql__run_sql` |
| **Poll long-running** | `mcp__claude_ai_Claude_Databricks_MCP_Connector__poll_sql_result` | (re-run / check via `run_sql`) |

Use whichever family the environment exposes. If neither is reachable, tell the user to enable their
Databricks MCP connector and provide the SQL for manual execution.

### Write / confirmation contract (HARD)
- **Read-only** statements may run freely for discovery and validation.
- **Any write or DDL** (`CREATE`, `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `TRUNCATE`, `ALTER`,
  any schema/table/view creation) — show the full statement and ask
  **"This is a write/DDL operation. Confirm to proceed?"** before executing. Each write needs its own
  fresh confirmation.

### No-hardcoding rule (HARD)
Never assume any catalog, schema, table, gold-view name, output directory, or cron schedule. Every one
of these comes from the user's config block (Section 2). Do not carry over names from prior runs or
examples in this file.

### Timezone — the one fixed constant
The timezone is **always India / IST**. Do not prompt for it.
- UTC → IST in SQL: `<col> + INTERVAL '330 MINUTES'`  (or `from_utc_timestamp(<col>, 'Asia/Kolkata')`)
- Databricks Workflow YAML: `timezone_id: "Asia/Kolkata"`

### Databricks SQL dialect quick rules
- `QUALIFY` works natively with window functions.
- `LATERAL VIEW EXPLODE` uses Spark semantics.
- Prefer `DESCRIBE TABLE EXTENDED` / `SHOW PARTITIONS` over `SELECT *` for schema exploration.
- Default `LIMIT 100` on exploratory SELECTs unless clearly aggregate.

---

## Section 1 — Phase 0: Pick the track

Determine the track from the user's input. Ask only if it is genuinely ambiguous.

| Signal in input | Track |
|---|---|
| Redshift SQL/proc/DDL pasted, no scheduling ask | **MIGRATE** (stop after validation report) |
| Already-Databricks SQL + "schedule / flow / pipeline / gold view / workflow" | **PIPELINE** |
| Redshift input **and** a scheduling ask | **MIGRATE → PIPELINE** (chained) |

If unclear, ask:
> Do you want me to (A) migrate Redshift SQL to Databricks, (B) build a scheduled pipeline from
> Databricks SQL you already have, or (C) migrate **and then** build a scheduled pipeline?

**MIGRATE sub-mode** (decide inside the migrate track):
- `CREATE PROCEDURE` / `CALL` / `pg_cron` / a job definition → **Job sub-mode**
- `CREATE TABLE` DDL, or a bare table name with "migrate / port / move table / create in Databricks" → **Table-Migration sub-mode**
- Otherwise → **Query sub-mode**

---

## Section 2 — Shared config block

Collect everything the chosen track needs in **one** message. If the user already supplied a value in
their request, use it and don't re-ask. Confirm inferred values; do not invent org-specific ones.

### For the MIGRATE track
- **Discovery catalogs** — which catalogs should I search to map your source tables? If the user
  doesn't know, run `SHOW CATALOGS;` (read-only MCP) and let them pick. Never assume catalog names.
- **Target FQN** (Table-Migration sub-mode only) — full `catalog.schema.table` for the new table.

### For the PIPELINE track
- **`{live_table}`** — full `catalog.schema.table` for the live (published) table.
- **`{staging_table}`** — defaults to `{live_table}` + `_staging` (same catalog & schema). Confirm or override.
- **`{gold_view}`** — full `catalog.schema.view` for the stable downstream view.
- **`{output_dir}`** — absolute directory where SQL files are written.
- **`{null_cols}`** — Task-2 null-check columns. Infer from the query's final SELECT (look for id/key
  columns and a primary amount column); list what you found and ask to confirm. Only hard-ask if you
  can't find at least 2.
- **`{zorder_cols}`** — 3–5 columns used in WHERE/JOIN/GROUP BY. Suggest from the query; confirm.
- **`{cron}`** — the Quartz cron schedule for the Workflow (e.g. `0 0 */4 * * ?`). Timezone is fixed IST.

All defaults are **structural** (derived from user-provided names). No catalog/schema name is ever assumed.

---

# TRACK A — MIGRATE (Redshift → Databricks)

## Phase A1: Parse & understand input

**A1.1 Extract all table references** — scan for `FROM`, `JOIN`, `INTO`, `UPDATE`, `INSERT INTO`; in
procedures also temp tables (`#temp`, `CREATE TEMP TABLE`), CTEs, subqueries. Build
`redshift_tables = [...]`.

**A1.2 Identify Redshift-specific constructs** — flag everything needing translation. Read
`references/dialect-map.md` for the full mapping. Key categories: functions (`DATEADD`, `DATEDIFF`,
`NVL`, `ISNULL`, `DECODE`, `GETDATE`, `TO_CHAR`, `CONVERT`), window (`LISTAGG`, `MEDIAN`), types
(`VARCHAR(MAX)`, `NVARCHAR`, `SMALLINT`, `BOOLEAN` (INT-backed), `SUPER`), DDL storage clauses
(`DISTKEY`, `SORTKEY`, `ENCODE`, `DISTSTYLE` — drop entirely), procedural (`RAISE INFO`,
`EXECUTE 'dynamic_sql'`, `$$ ... $$`), and `LOCK TABLE` (remove — Delta uses optimistic concurrency).

## Phase A2: Discover tables via MCP

**A2.1 Search the user's discovery catalogs** (Section 2) — never a hardcoded list. For each table:
```sql
SHOW TABLES IN <catalog> LIKE '*<table_name>*';
```
If `SHOW TABLES IN <catalog>` needs a schema, enumerate first:
```sql
SHOW SCHEMAS IN <catalog>;
SHOW TABLES IN <catalog>.<schema> LIKE '*<table_name>*';
```

**A2.2 Build table mapping** — `redshift_table → catalog.schema.table` for each. If a table is not
found in any searched catalog: flag `⚠ TABLE NOT FOUND: <name>` and ask whether it's a temp table, a
Redshift-only staging table, or lives under a different name. Do not rewrite that table until resolved.
If found in multiple catalogs, list all and ask the user to confirm the correct one.

**A2.3 Fetch schema** for each matched table:
```sql
DESCRIBE TABLE <catalog>.<schema>.<table>;
```
Store columns, types, nullability — feeds the rewrite and the schema-diff validation.

## Phase A3: Rewrite SQL

Apply all translations from `references/dialect-map.md`, systematically:
- **A3.1 Tables** — replace every Redshift reference with the fully-qualified Databricks equivalent from A2.
- **A3.2 Functions** — `GETDATE()`→`CURRENT_TIMESTAMP()`; `NVL`/`ISNULL`→`COALESCE`;
  `DECODE`→`CASE WHEN`; `TO_CHAR`→`DATE_FORMAT` (convert the format string too);
  `LISTAGG(...)`→`array_join(collect_list(col), ',')`; `TOP N`→`LIMIT N`; `VARCHAR(MAX)`→`STRING`.
  `DATEADD`/`DATEDIFF` are unchanged. `||` works in Databricks. UTC→IST uses `+ INTERVAL '330 MINUTES'`.
- **A3.3 Temp tables** — `CREATE TEMP TABLE #foo AS ...` → `CREATE OR REPLACE TEMP VIEW foo AS ...`
  (or a CTE chain); strip the `#`.
- **A3.4 Stored-procedure body (Job sub-mode)** — strip `CREATE PROCEDURE` to raw statements;
  `EXECUTE 'sql'`→`EXECUTE IMMEDIATE 'sql'`; `RAISE INFO 'msg'`→`SELECT 'msg'`; remove `BEGIN…END`,
  `COMMIT`/`ROLLBACK` (Delta auto-commits per statement).
- **A3.5 Output** — present rewritten SQL with inline comments on non-obvious changes, using these
  tags consistently (never mix their meaning):
  ```sql
  -- [MIGRATED] GETDATE() → CURRENT_TIMESTAMP()
  -- [TABLE] schema.orders → <catalog>.<schema>.orders
  -- [OPTIMIZED] pre-flattened scalar column — no path parsing needed
  -- [FLAG] pre-existing name collision with ubq.tenure_start_date — see notes
  ```
  - `[MIGRATED]` — a direct syntax/function translation (Redshift → Databricks), no behavior change.
  - `[OPTIMIZED]` — a deliberate improvement beyond literal translation (see A3.6).
  - `[FLAG]` — a risk or gotcha worth a human double-check, not a translation at all (ambiguous
    naming, a business-rule edge case, an assumption made to keep migrating). Lighter-weight than a
    Layer-2 validation finding — use it for anything worth noting inline as you write the query.
  - If a project-wide SQL rule (e.g. this project's `deleted_at IS NULL` — ALWAYS convention) is
    deliberately **not** applied to preserve exact parity with the original Redshift logic, say so
    explicitly: `-- NOTE: original has no deleted_at filter here; kept as literal parity per
    instruction` — never silently add or silently omit a standard rule without a comment either way.

- **A3.6 Prefer pre-flattened scalar columns over `variant` path extraction** — Databricks CDC
  ingestion for JSON/JSONB source columns (per `table_documentation_guide.md`'s flattened-column
  rule) often auto-generates a pre-flattened scalar column alongside the raw `variant` column (e.g.
  `payment_details_payableafterpaymentoffers` next to `payment_details`). When both exist, use the
  flattened column — it avoids per-row path-parsing cost and sidesteps `variant` gotchas like
  `INVALID_EXTRACT_BASE_FIELD_TYPE` on array indices. Verify the flattened column actually exists
  and holds data (`DESCRIBE TABLE` / a sample query) before relying on it — some fields never get
  flattened (arrays don't flatten into per-index scalars) and still need a full `variant` path
  extraction from the root column; tag that case `[FLAG]` so it's not mistaken for an oversight.

- **A3.7 Metabase destination** — if the user says the migrated query is going into a Metabase
  question (not a notebook/Workflow), Metabase's optional-filter template syntax is valid SQL output:
  `WHERE 1=1 [[AND fur_id = {{fur_id}}]]` — a bracketed clause that Metabase only includes when the
  `{{variable}}` filter is set. Keep it as the last `WHERE` clause; don't try to translate it to
  plain SQL.

## Phase A4: Validation (4 layers, via MCP)

1. **Syntax** — `EXPLAIN <rewritten_sql>;` → must return a plan. On error, report exact message, fix, re-run.
2. **Schema diff** — for each table, compare query-referenced columns vs `DESCRIBE TABLE`:
   ✅ all referenced columns exist; ✅ type compatibility (flag `INT`↔`BIGINT`, `VARCHAR`↔`STRING`, dates);
   ⚠ columns in the table but not the query are informational; ❌ referenced-but-missing columns block.
3. **Row count** — run `SELECT COUNT(*)` on the main driving table(s) with the original filters; ask the
   user for the Redshift count; flag if they differ by >1%.
4. **Spot-check** — `SELECT * FROM (<rewritten_sql>) t LIMIT 10;`; eyeball for unexpected NULLs,
   negative amounts, future dates; ask the user to confirm the sample looks right.

## Phase A5: Validation report
```
╔══════════════════════════════════════════════════════╗
║         MIGRATION VALIDATION REPORT                  ║
╠══════════════════════════════════════════════════════╣
║ Layer 1 — Syntax (EXPLAIN)    ✅ PASS                ║
║ Layer 2 — Schema Diff         ⚠  N WARNING(S)        ║
║ Layer 3 — Row Count           ✅ <n> rows            ║
║ Layer 4 — Column Spot-Check   ✅ PASS                ║
╠══════════════════════════════════════════════════════╣
║ MIGRATION STATUS: ✅ READY / ⚠ READY WITH WARNINGS  ║
╚══════════════════════════════════════════════════════╝
```

**End of MIGRATE for Query sub-mode:** if the user asked to chain (Track C), hand the rewritten +
validated SQL straight into **Track B — PIPELINE** as `{USER_QUERY}`. Otherwise stop here.

## Phase A6: Job sub-mode — Workflow YAML + notebook

**A6.1 Notebook** — split the procedure into logical SQL cells (one operation per cell), output as a
`.sql` file with `-- COMMAND ----------` delimiters.

**A6.2 Workflow YAML** — timezone is fixed IST; cron via `references/cron-conversion.md`:
```yaml
# databricks_workflow_<job_name>.yml
name: <job_name>_migrated
schedule:
  quartz_cron_expression: "<converted_cron>"   # see references/cron-conversion.md
  timezone_id: "Asia/Kolkata"                   # fixed: India / IST
tasks:
  - task_key: run_sql_notebook
    notebook_task:
      notebook_path: <user-supplied notebook path>
      source: WORKSPACE
    existing_cluster_id: "<FILL_IN>"            # user supplies cluster ID
email_notifications:
  on_failure: ["<FILL_IN_EMAIL>"]
  on_success: []
```

## Phase A7: Table-Migration sub-mode

**A7.1 Acquire & parse DDL** — if the user pasted full `CREATE TABLE`, parse it. If only a table name,
ask them to run on Redshift and paste back:
```sql
SELECT column_name, type, notnull, sortkey, distkey, encoding
FROM pg_table_def
WHERE tablename = '<table>' AND schemaname = '<schema>'
ORDER BY ordinal_position;
```
Record columns/types/nullable/default + constraints + Redshift storage clauses. Flag `SUPER`,
`HLLSKETCH`, `GEOMETRY`, `TIMESTAMPTZ`, `BOOLEAN`, and function-based `DEFAULT`s for special handling.

**A7.2 Translate schema** (`references/type-map.md`) — column by column:
`VARCHAR(n)`/`VARCHAR(MAX)`/`NVARCHAR(n)`→`STRING`; `DECIMAL(p,s)` keep exactly;
`TIMESTAMPTZ`→`TIMESTAMP` (+ comment: UTC stored; apply `+ INTERVAL '330 MINUTES'` for IST in queries);
`SUPER`→`VARIANT` (+ comment); `HLLSKETCH`/`GEOMETRY`→drop column (+ comment); `TIME`→`STRING`;
`DEFAULT GETDATE()`/`SYSDATE`→`DEFAULT CURRENT_TIMESTAMP()`.
Strip all Redshift storage clauses (`DISTKEY`, `DISTSTYLE`, `SORTKEY`/`COMPOUND`/`INTERLEAVED`,
`ENCODE`, `BACKUP`, `MAXVARCHAR`) with one block comment noting what was removed.
Constraints: `PRIMARY KEY`/`UNIQUE` → comment only (Delta doesn't enforce); `FOREIGN KEY` → drop;
`CHECK` → separate `ALTER TABLE ... ADD CONSTRAINT`; `NOT NULL`/`DEFAULT` → keep if translatable.

**A7.3 Recommendations** (present separately, user confirms before adding):
`PARTITIONED BY (<date_col>)` if the table is log/event/history/fact/transaction or had a date SORTKEY;
post-load `OPTIMIZE ... ZORDER BY (<cols>)` if non-date SORTKEY existed; always suggest
`TBLPROPERTIES ('delta.autoOptimize.optimizeWrite'='true','delta.autoOptimize.autoCompact'='true')`.

**A7.4 Target destination** — ask once for the full `catalog.schema.table` (no preset catalog options).
Confirm the schema exists via `SHOW SCHEMAS IN <catalog>;`; if missing, prepend
`CREATE SCHEMA IF NOT EXISTS <catalog>.<schema>;`.

**A7.5 Final DDL** — assemble `CREATE TABLE IF NOT EXISTS <target> (...) USING DELTA [PARTITIONED BY ...]
COMMENT '...' TBLPROPERTIES (...);` plus any post-creation `ALTER TABLE` (CHECK constraints) and
`OPTIMIZE ... ZORDER`. Then ask: **Y** (execute via write-capable MCP) / **N** (copy to run) /
**E** (edit first).

**A7.6 Execute & validate** — on confirm, run via write-capable MCP (poll if long-running). Then
`DESCRIBE TABLE <target>;` and compare column count (expected = source minus dropped columns); and
`SHOW TABLES IN <catalog>.<schema> LIKE '<table>';` must return one row. Stop on mismatch.

**A7.7 Data migration (optional)** — ask: (1) schema only / (2) CTAS-federated / (3) UNLOAD→S3→COPY INTO.
- **CTAS**: verify source reachable, then `CREATE OR REPLACE TABLE <target> USING DELTA ... AS SELECT
  <cols with casts> FROM <source>;` — cast `TIMESTAMPTZ`→`TIMESTAMP`, INT-backed `BOOLEAN`→`BOOLEAN`,
  `SUPER`→`PARSE_JSON(CAST(col AS STRING))`. Post-load `COUNT(*)`; ask for Redshift count; flag >0.1% diff.
- **UNLOAD→S3→COPY INTO**: guide `UNLOAD (...) TO 's3://...' FORMAT AS PARQUET`; confirm external location
  via `SHOW EXTERNAL LOCATIONS;`; then `COPY INTO <target> FROM 's3://...' FILEFORMAT = PARQUET`.

**A7.8 Migration summary report** — source/target, columns translated/dropped, type changes, clauses
removed, constraint handling, execution result, DESCRIBE check, data-migration result, action items
(TIMESTAMPTZ IST offsets, SUPER/VARIANT query audit, ZORDER timing, dropped columns).

## MIGRATE — error handling
| Situation | Action |
|---|---|
| MCP unreachable | Tell user to enable the Databricks MCP; give manual lookup steps |
| Table in multiple catalogs | List matches, ask user to pick |
| Temp `#foo` not in Databricks | Auto-convert to `TEMP VIEW`, note in report |
| Redshift UDF referenced | Flag for manual reimplementation; skip in rewrite |
| `pg_catalog` / `information_schema` refs | Replace with `system.information_schema` |
| Transaction block | Remove `BEGIN`/`COMMIT`; Delta auto-commits per statement |
| `CREATE TABLE` "schema does not exist" | Add `CREATE SCHEMA IF NOT EXISTS`, re-execute |
| `CREATE TABLE` "already exists" | Ask: `CREATE OR REPLACE` or keep? Never auto-replace |
| DESCRIBE column-count mismatch | Stop, report, re-examine DDL before any data migration |
| CTAS source not found | Fall back to UNLOAD→S3→COPY INTO |
| Column = reserved word (`date`, `time`, `schema`) | Backtick-quote it; note in report |

---

# TRACK B — PIPELINE (Databricks SQL → staging pipeline + gold view)

Input: `{USER_QUERY}` (Databricks SELECT — either pasted, or handed over from Track A). Do **not**
modify the query logic. All table/view names come from the Section 2 config (`{staging_table}`,
`{live_table}`, `{gold_view}`, `{output_dir}`, `{null_cols}`, `{zorder_cols}`, `{cron}`).

## Phase B0: Output mode
| User says | Mode |
|---|---|
| "notebook", "single file", "one file", "all in one block" | **Notebook mode** |
| "4 tasks", "separate files", "task files" | **Multi-file mode** |
| Not specified | Ask: single notebook (cells per block) or 4 separate SQL task files? |

**FQN parsing helper:** from each FQN `catalog.schema.name`, split on `.` to get the three parts.
The schema-diff check (below) needs them as literals in `information_schema` filters — derive them from
`{staging_table}` and `{live_table}`, never hardcode.

## Phase B1 — Multi-file mode: write 4 SQL files into `{output_dir}`

### File 1 — `task1_write_staging.sql`
```sql
-- ============================================================================
-- TASK 1: WRITE STAGING
-- PURPOSE : Full refresh into {staging_table}. If this fails mid-run, the live
--           table ({live_table}) remains untouched.
-- NEXT    : task2_validate_staging.sql
-- ============================================================================

CREATE OR REPLACE TABLE {staging_table} AS
{USER_QUERY}
```
Injection: paste the query verbatim after `AS`. If the final outermost SELECT lacks a refresh stamp, add
`current_timestamp() + INTERVAL '330 MINUTES' AS refreshed_at` (IST) as its last column. Never touch CTEs
or inner SELECTs. Preserve all formatting.

### File 2 — `task2_validate_staging.sql`
Substitute `{staging_table}`, `{live_table}`, the parsed `{catalog}/{schema}/{table}` parts, and the
`{null_cols}` list.
```sql
-- ============================================================================
-- TASK 2: VALIDATE STAGING  — 4 checks; any failure RAISE_ERRORs and blocks the swap.
--   1 Empty  2 Row-count >=90% of live  3 Schema (no live col missing)  4 Key cols not all-NULL
-- DEPENDS ON: task1   NEXT: task3
-- ============================================================================

-- CHECK 1: staging not empty
SELECT CASE WHEN COUNT(*) = 0
  THEN RAISE_ERROR('VALIDATION FAILED: Staging table is empty. Swap blocked.') END
FROM {staging_table};

-- CHECK 2: staging row count >= 90% of live
SELECT CASE WHEN staging_count < (live_count * 0.90)
  THEN RAISE_ERROR(CONCAT(
    'VALIDATION FAILED: Row count check failed. ',
    'Staging rows: ', CAST(staging_count AS STRING),
    ' | Live rows: ',  CAST(live_count    AS STRING),
    ' | Threshold (90%): ', CAST(CAST(live_count * 0.90 AS BIGINT) AS STRING), '. Swap blocked.')) END
FROM (
  SELECT (SELECT COUNT(*) FROM {staging_table}) AS staging_count,
         (SELECT COUNT(*) FROM {live_table})    AS live_count
);

-- CHECK 3: schema match — no live column missing from staging
-- {live_catalog}/{live_schema}/{live_name} and {stg_catalog}/{stg_schema}/{stg_name}
-- are the parsed parts of {live_table} and {staging_table}.
SELECT CASE WHEN COUNT(*) > 0
  THEN RAISE_ERROR(CONCAT(
    'VALIDATION FAILED: Schema mismatch. Columns in live but missing from staging: ',
    ARRAY_JOIN(COLLECT_LIST(column_name), ', '), '. Swap blocked.')) END
FROM (
  SELECT column_name FROM information_schema.columns
  WHERE table_catalog = '{live_catalog}' AND table_schema = '{live_schema}' AND table_name = '{live_name}'
  EXCEPT
  SELECT column_name FROM information_schema.columns
  WHERE table_catalog = '{stg_catalog}' AND table_schema = '{stg_schema}' AND table_name = '{stg_name}'
);

-- CHECK 4: key business columns must not be entirely NULL  (one pair per {null_cols} column)
SELECT CASE
  WHEN {null_col_1}_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: {null_col_1} is entirely NULL in staging.')
  WHEN {null_col_2}_nulls = total_rows THEN RAISE_ERROR('VALIDATION FAILED: {null_col_2} is entirely NULL in staging.')
  END
FROM (
  SELECT COUNT(*) AS total_rows,
         COUNT_IF({null_col_1} IS NULL) AS {null_col_1}_nulls,
         COUNT_IF({null_col_2} IS NULL) AS {null_col_2}_nulls
  FROM {staging_table}
);

-- All checks passed — audit row
SELECT 'VALIDATION PASSED' AS status,
  (SELECT COUNT(*) FROM {staging_table}) AS staging_row_count,
  (SELECT COUNT(*) FROM {live_table})    AS live_row_count,
  current_timestamp() + INTERVAL '330 MINUTES' AS validated_at;
```
Expansion: one `WHEN {col}_nulls = total_rows THEN RAISE_ERROR(...)` and one
`COUNT_IF({col} IS NULL) AS {col}_nulls` per `{null_cols}` column. Match the pattern exactly.

### File 3 — `task3_swap_and_cleanup.sql`
```sql
-- ============================================================================
-- TASK 3: ATOMIC SWAP + CLEANUP — promote validated staging to live via DROP + RENAME.
-- DEPENDS ON: task2
-- ============================================================================

-- STEP 1: drop current live to free the name (safe — Task 2 passed; consumers use the gold view)
DROP TABLE IF EXISTS {live_table};

-- STEP 2: promote staging → live (metadata-only RENAME in Delta)
ALTER TABLE {staging_table} RENAME TO {live_name};

-- STEP 3: stamp refresh metadata (EXECUTE IMMEDIATE — SET TBLPROPERTIES can't take function calls)
EXECUTE IMMEDIATE CONCAT(
  "ALTER TABLE {live_table} SET TBLPROPERTIES (",
  "'last_refreshed_at' = '", string(current_timestamp() + INTERVAL '330 MINUTES'), "', ",
  "'refresh_type' = 'full_refresh', 'refresh_schedule' = 'configured_in_workflow')");

-- STEP 4: optimize for downstream reads
OPTIMIZE {live_table} ZORDER BY ({zorder_cols});

-- final confirmation (appears in the Workflow run log)
SELECT 'SWAP SUCCESSFUL' AS status, COUNT(*) AS live_row_count,
       current_timestamp() + INTERVAL '330 MINUTES' AS swapped_at
FROM {live_table};
```
Note: `RENAME TO` takes the bare new table name (`{live_name}`), not the full FQN, since the staging
table already lives in the target catalog/schema.

### File 4 — `task4_view_{view_name}.sql`  (one-time; NOT added to the Workflow)
```sql
-- ============================================================================
-- TASK 4: ONE-TIME GOLD VIEW SETUP — stable view so consumers never point at the
--         materialized table (dropped+renamed every cycle). Run ONCE via MCP.
-- ============================================================================
CREATE OR REPLACE VIEW {gold_view} AS SELECT * FROM {live_table};
```

## Phase B1-N — Notebook mode: write one `.sql` notebook into `{output_dir}`

Single file `{view_name}_notebook.sql`, cells delimited by `-- COMMAND ----------`. Cells run
top-to-bottom; a `RAISE_ERROR` stops the notebook, so the validation gates work like multi-file mode.
Cells in order: header → (1) WRITE STAGING (`CREATE OR REPLACE TABLE {staging_table} AS {USER_QUERY}`)
→ (2) empty check → (3) row-count check → (4) schema-drift check → (5) null check → (6) passed/audit row
→ (7) drop live → (8) rename staging→live → (9) stamp metadata → (10) `OPTIMIZE ... ZORDER` → (11) final
confirmation. Use the **exact same SQL bodies** as the multi-file templates above (same IST stamps, same
parsed `information_schema` literals). The gold-view cell is **not** saved in the notebook — it's created
via MCP in Phase B2. (If the user wants it for reference, add it as a trailing cell commented
"Run ONCE manually. Do NOT include in the scheduled Workflow run.")

## Phase B2 — Create the gold view via MCP
Show the Task-4 DDL and ask:
> This is a DDL operation that will create/replace `{gold_view}`. Confirm to proceed?

On confirmation, execute via the **write-capable** MCP tool. Report the result
("View `{gold_view}` is live."). On permission failure, give the user the SQL to run manually and
explain the constraint.

## Phase B3 — Databricks Workflow setup guide

**Multi-file mode** — 3-task chain (Task 4 already done, not scheduled):
1. Workflows → Create job.
2. Task `write_staging` — type SQL → `{output_dir}/task1_write_staging.sql`.
3. Task `validate_staging` — depends on `write_staging` → `task2_validate_staging.sql`.
4. Task `swap_and_cleanup` — depends on `validate_staging` → `task3_swap_and_cleanup.sql`.
5. Add schedule: cron `{cron}`, `timezone_id` Asia/Kolkata (IST).
6. Run once manually before enabling the schedule.

**Notebook mode** — 1-task job: upload the notebook, create one Notebook task pointing at it, set
schedule (cron `{cron}`, IST), run once manually.

Downstream consumers query **`{gold_view}`** — never the materialized table directly.

---

## Section 5 — Output checklists

**MIGRATE track:** 1) table mapping (Redshift→Databricks FQN), 2) flagged constructs + handling,
3) rewritten SQL with inline comments, 4) 4-layer validation report, 5) (Job sub-mode) notebook + YAML
or (Table sub-mode) the 10-item table-migration deliverables, 6) action items (cluster ID, UDFs, unfound
tables, IST offsets).

**PIPELINE track:** 1) config echo (all FQNs, dir, null/zorder cols, cron), 2) the SQL file(s) written
to `{output_dir}`, 3) gold-view DDL + MCP execution result, 4) the Workflow setup guide, 5) reminder that
consumers use `{gold_view}`.

## Reference files
- `references/dialect-map.md` — Redshift → Databricks function/syntax mapping (read in Phase A3).
- `references/type-map.md` — Redshift → Databricks data-type equivalence (read in Phase A7 / schema diff).
- `references/cron-conversion.md` — standard/pg_cron → Quartz cron (read in Phase A6 / B3).
