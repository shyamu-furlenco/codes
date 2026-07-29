---
name: databricks-table-comments
description: >
  Produces accurate, LLM-safe COMMENT ON TABLE / column-level COMMENT DDL for a Databricks
  table or view, so a Data Agent (or any human) can query it correctly without re-reading the
  source. Two tracks selected in Phase 0: (1) SILVER — a raw CDC-replica table (items, orders,
  revenue_recognitions, ...), documented by reading SMS/Furbooks Java source + validating live
  Databricks data. (2) ANALYTICS — a derived/materialized table or gold view built by a custom
  SQL pipeline (staging/validate/swap/gold-view pattern), documented by reading its defining SQL
  and cross-referencing the Documentation repo's business glossary.
  TRIGGER when the user says "comment this table/view", "add column comments", "document this
  table's comments", "make this table's comments LLM-safe", "add COMMENT clauses", "comment
  <table> in Databricks", or asks what should go in a table's/view's comments.
  NO HARDCODING: the target catalog.schema.table (or view) always comes from the user.
---

# Databricks Table Comments

Two tracks, decided in Phase 0: **SILVER** (raw CDC source table) or **ANALYTICS** (derived
table / gold view from a custom SQL pipeline). Both end at the same deliverable — `COMMENT` DDL —
but investigate completely differently.

---

## Section 0 — Conventions

### MCP tools (dual-environment)

| Role | Claude Desktop (connector) | Claude Code (existing setup) |
|---|---|---|
| **Read-only** (DESCRIBE / SHOW / SELECT) | `mcp__claude_ai_Claude_Databricks_MCP_Connector__execute_sql_read_only` | `mcp__databricks-sql__run_sql` |
| **Write-capable** (ALTER / COMMENT ON / CREATE OR REPLACE) | `mcp__claude_ai_Claude_Databricks_MCP_Connector__execute_sql` | `mcp__databricks-sql__run_sql` |
| **Poll long-running** | `mcp__claude_ai_Claude_Databricks_MCP_Connector__poll_sql_result` | (re-run / check via `run_sql`) |

Use whichever family the environment exposes. If neither is reachable, tell the user to enable
their Databricks MCP connector and hand them the SQL to run manually.

### Write / confirmation contract (HARD)
- **Read-only** statements (`DESCRIBE`, `SHOW CREATE`, `SELECT`, `information_schema` queries) run
  freely for discovery.
- **Any write or DDL** (`ALTER TABLE`, `COMMENT ON TABLE`, `CREATE OR REPLACE VIEW`) — show the
  full statement and ask **"This is a write/DDL operation. Confirm to proceed?"** before executing.
  Each write needs its own fresh confirmation. If applying to a local notebook file instead of
  live Databricks, still show the diff before writing it.

### No-hardcoding rule (HARD)
Never assume the target catalog/schema/table/view. It always comes from the user. Don't carry
over names from a prior run or from examples in this file.

### External references (read by absolute path — do not duplicate their content here)
- `/Users/furlenco/Documents/Documentation/knowledge/table_documentation_guide.md` — the SILVER
  track's investigation methodology (Java source + Databricks validation), plus the 3 standard
  caveats and the common-accuracy-traps table. Read in full before starting a SILVER track.
- `/Users/furlenco/Documents/Documentation/knowledge/glossary.md`,
  `/Users/furlenco/Documents/Documentation/knowledge/evals/cases.json` (+ `rubric.md`),
  `/Users/furlenco/Documents/Documentation/knowledge/query_patterns.md` — the production
  business-glossary/eval/query-pattern knowledge base a Claude Data Agent actually reads.
  Grep these for the target table/view in both tracks.
- `/Users/furlenco/Documents/codes/.claude/skills/sql-intelligence/references/furlenco-tables.md`
  and `.../platform-rules.md` — Furlenco domain conventions (state filters, vertical filter,
  monetary casting, timezone) to phrase comments in the right business language.
- Project `CLAUDE.md` (already in context) — state filters, monetary/date conventions, common
  pitfalls (fan-out, `invoice_cycles` ≠ `revenue_recognitions`, UTC vs IST, `is_migrated`, etc.)
  to check against when writing caveats.

---

## Phase 0 — Identify & classify the target

1. Ask for the target `catalog.schema.table_or_view` if not already given.
2. Read-only: `DESCRIBE TABLE EXTENDED <fqn>` — current columns, types, existing comments, object
   type (TABLE/VIEW), location, and (if present) refresh-related `TBLPROPERTIES`
   (`last_refreshed_at`, `refresh_type`).
3. Classify:
   - Lives in a CDC/silver schema (e.g. `furlenco_silver.*`) and is continuously updated, never
     dropped/recreated → **SILVER track**.
   - Is a view, or a table in an analytics/materialized-tables/gold schema whose refresh job does
     `CREATE OR REPLACE TABLE`/`DEEP CLONE`/`DROP`+`RENAME` → **ANALYTICS track**. If it's a table
     (not a view), ask the user for the pipeline notebook/SQL that defines it — the live table's
     own history won't retain the original `SELECT` once it's been swapped, the same way
     `delivered_revenue_base_query`'s materialized table doesn't carry Task 1's staging SQL.
   - Ambiguous → ask the user directly which it is.
4. **Stability check** — if the target itself gets recreated on refresh and no stable wrapping
   view exists yet, warn the user: comments applied directly to it will be wiped on the next
   refresh. Ask whether to (a) target an existing gold view over it instead, or (b) create one
   first (the `databricks-sql-pipeline` skill's Task-4 pattern: a view created once, outside the
   scheduled Workflow, that the materialized table sits behind).

---

## Phase A — SILVER track

Read `table_documentation_guide.md` in full, then work through:

- **Phase 1 (source code, Steps 1–7)** — migrations for the DDL/column list, the entity class for
  types/nullability/constraints, event handlers & JPA listeners for lifecycle column changes,
  enums for state values and named groupings (with eligibility-method guards), DTOs for
  JSONB/`variant` structure, the `display_id` generator format, repository query patterns.
- **Phase 2 (Databricks validation, Steps 8–12)** — verify column list/types via
  `browse_catalog`/`information_schema.columns`, row count, state distribution percentages, NULL
  rates for nullable columns, real sample values, and a business-metric sanity check.

Translate every finding into `COMMENT` text (not markdown prose) — the same *content* the guide
puts in a `tables/[name].md`, but written as terse `ALTER TABLE ... ALTER COLUMN ... COMMENT`
strings: state meanings + percentages, state groupings and their guards, lifecycle column changes,
FK join hints, unique/CHECK-constraint caveats, `display_id` format. Always fold in the guide's 3
standard caveats (UTC storage, boolean-string columns, `_rescued_data`) wherever the relevant
columns exist. If a `tables/[name].md` doesn't exist for this table, mention that as an aside and
ask if the user separately wants one — that's the existing guide's job, not this skill's.

---

## Phase B — ANALYTICS track

Generalizes the process used for `delivered_revenue_base_query`.

**B1. Get the defining SQL** — the pipeline notebook cell(s), or `SHOW CREATE VIEW <fqn>` if it's
already a view with no separate notebook. Never modify the query logic while investigating.

**B2. Analyze the query directly for what a comment must warn about:**
- **Grain** — look for `QUALIFY`/`ROW_NUMBER()`/`DENSE_RANK()` dedup logic, and check whether
  every branch of a `UNION ALL` applies the *same* dedup (an asymmetric cap across entity types,
  like items/attachments being capped to their first cycle while VAS isn't, is exactly the kind of
  thing that silently breaks a naive `SUM(...)`).
- **Scope filters** — vertical, state, `deleted_at`, cancelled/invalidated exclusions baked into
  the `WHERE` clause. These define what the table does *not* cover.
- **Business-logic columns** — `CASE WHEN` classifications (e.g. New vs Upsell) — is the "obvious"
  column safe to filter/count by, or does correct usage require a different column/formula
  (checked in B3)?
- **Timezone** — only columns with an explicit `+ INTERVAL 330 MINUTES` (or
  `from_utc_timestamp`) conversion are IST; everything else is whatever the source column already
  was (often a plain `DATE` needing no conversion). State this explicitly per column — don't leave
  it to be assumed either way.
- **Refresh mechanics** — full `CREATE OR REPLACE`/`DEEP CLONE` (point-in-time snapshot — rows can
  disappear on the next refresh) vs. incremental/append (historical ledger). This changes whether
  past query results should be treated as stable.

**B3. Cross-reference the Documentation repo** — grep `glossary.md`, `evals/cases.json`,
`query_patterns.md` for the table/view name. For every hit, extract the canonical formula/definition
and reconcile it against B2's findings — this is where a documented pattern can reveal that the
"obviously correct" column usage is actually wrong (e.g. a count formula that deliberately avoids a
categorical column because it fans out). If the user hands you an example downstream query (as
opposed to just naming the table), analyze that query the same way for additional formula/grain
facts before drafting comments.

**B4. No existing doc reference found?** Ask the user: "No existing glossary/eval_case/query_pattern
entry references this table — want me to draft a candidate `glossary.md` entry?" If yes, draft one
in the exact format used there (`Definition` / `SQL` / `Owner` / `Last updated`) and show it. Do
**not** write to the Documentation repo without a separate, explicit confirmation — it's a
distinct, team-owned resource with its own commit conventions.

---

## Phase C — Draft the `COMMENT` DDL

- **View, or notebook-sourced table** → re-declare it exactly as before but with comments added,
  matching the Task-4 pattern:
  ```sql
  CREATE OR REPLACE VIEW <fqn> (
    <col1> COMMENT '...',
    <col2> COMMENT '...',
    ...
  )
  COMMENT '...'
  AS <original SELECT — untouched>;
  ```
- **Directly-commentable table** (SILVER, or any table that's never recreated) →
  ```sql
  COMMENT ON TABLE <fqn> IS '...';
  ALTER TABLE <fqn> ALTER COLUMN <col> COMMENT '...';  -- one per column
  ```

Comment content should read like the `delivered_revenue_base_query` Task-4 example: grain, scope,
point-in-time vs. ledger behavior, numbered primary use cases with the exact aggregation formula
for each, explicit "don't use X for Y, it overcounts/undercounts — use Z instead" warnings where
B2/B3 found one, and a one-line pointer to which Documentation entry it was verified against.

### Standard deliverable file (both tracks)

Every run produces one `.sql` file at
`/Users/furlenco/Documents/Documentation/knowledge/column_comments/<table>_column_comments.sql`
(filename = bare table name, no schema prefix — matches the existing `items_`, `orders_`,
`payments_`, `transactions_column_comments.sql` files in that folder, which are the canonical
worked examples; re-read one before drafting if it's been a while). Every file follows this exact
shape — do not improvise a different structure:

```sql
-- =====================================================================================
-- COMMENT DDL for <catalog>.<schema>.<table>  (<one-line service/system note>)
-- =====================================================================================
-- Generated: <YYYY-MM-DD>
-- Track:     SILVER (raw CDC-replica table — safe to comment directly; comments persist
--            across CDC merges since the table is never dropped/recreated).
--            -- or, for ANALYTICS: describe the refresh mechanic and whether comments survive it
-- Sources:   <every source read: doc path(s), Java source paths / JS model files, migration
--            files, or defining pipeline SQL> + live Databricks validation (<date>, ~<row count>
--            rows).
-- Coverage:  1 table comment + <N> column comments (<scope note: "all live columns" or an
--            explicit exclusion with reason, e.g. "BASE columns only — the ~190 flattened
--            response_params_* columns are intentionally left uncommented (sparse, high-null
--            raw gateway-echo fields)">), in live ordinal order.
--
-- HOW TO RUN: paste into the Databricks SQL editor and run. Nothing here writes data —
--             only metadata (COMMENT). Inner single quotes are doubled ('') per SQL.
--
-- VERIFY (after running): the query at the bottom should return <N> non-null comments.
-- =====================================================================================


-- ---------------------------------------------------------------------------------------
-- TABLE COMMENT
-- ---------------------------------------------------------------------------------------
COMMENT ON TABLE <fqn> IS
'<ONE dense paragraph, self-explanatory with no external doc needed to act on it:
grain + approx row count + refresh cadence + point-in-time-vs-ledger note, then numbered
QUERY RULES (the filters/casts/success-conditions someone must get right), then JOIN RULES
(every FK, including the ones that are NOT what they look like — e.g. "never join X directly
to Y, go via Z"), then a closing "Dominant values:" clause naming the columns/values that
cover the overwhelming majority of rows so a reader isn't surprised by skew.>';


-- ---------------------------------------------------------------------------------------
-- COLUMN COMMENTS (live ordinal order)
-- ---------------------------------------------------------------------------------------

ALTER TABLE <fqn> ALTER COLUMN <col> COMMENT
'<ONE short, self-contained sentence or two per column — small and self-explanatory, not a
restatement of the full table doc. Pack in, inline, whatever makes this column usable without
re-reading source: enum decode as "0=X, 1=Y, 2=Z" with the business meaning of each value; which
value is the "success"/dominant one; FK target and what it joins for; PII flag; boolean-as-string
note ("STRING '' true''/''false'' — compare = ''true''"); UTC-storage + IST-conversion snippet for
timestamps; NULL/deprecated note if a column is legacy or always-NULL in current data.>';

-- ... one ALTER per column, covering every live column unless explicitly excluded (with reason,
-- per the Coverage line above) — always include the standard CDC system columns when present
-- (`Op`, `cdc_at`, `_rescued_data`, `ingestion_timestamp`) with the same terse system-column
-- wording used in items/orders/payments/transactions.


-- ---------------------------------------------------------------------------------------
-- VERIFY (run after the statements above) — expect <N> rows
-- ---------------------------------------------------------------------------------------
-- SELECT column_name, comment
-- FROM <catalog>.information_schema.columns
-- WHERE table_schema = '<schema>'
--   AND table_name   = '<table>'
--   AND comment IS NOT NULL
-- ORDER BY ordinal_position;
```

Calibrate density per column to what a query-writer actually needs — a plain `billing_city`
column gets one short clause; a multi-value INT enum with skewed distribution gets the full
decode + dominant-value note. Never pad a simple column to look thorough, and never compress an
enum/join-heavy column to look terse — match `payments_column_comments.sql`'s column-by-column
judgment call, not a fixed line-length target.

---

## Phase D — Confirm & execute

Show the full statement(s). Ask **"This is a write/DDL operation. Confirm to proceed?"** per
Section 0. On confirmation:
- Notebook-based → apply via `NotebookEdit`.
- Live-table-based → run via the write-capable MCP tool (poll if long-running).

Then re-run `DESCRIBE TABLE EXTENDED <fqn>` to verify the comments landed, and report a short
before/after summary to the user.

---

## Output checklist
1. Track chosen (SILVER/ANALYTICS) and why.
2. Stability check result (target commented directly, or redirected to/via a gold view).
3. Key findings from B2/A-Phase-1&2 (grain, scope, timezone, refresh mechanics).
4. Documentation cross-reference result — matched entries, or the drafted glossary proposal.
5. The full `COMMENT` DDL, written to `knowledge/column_comments/<table>_column_comments.sql`
   following the Standard deliverable file template in Phase C — confirm it does before showing it.
6. Execution result (or "drafted only, run manually" if the user declined).
