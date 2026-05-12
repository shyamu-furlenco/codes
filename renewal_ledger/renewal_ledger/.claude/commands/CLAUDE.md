# CLAUDE.md — Data Professional Config

> Auto-loaded by Claude Code at session start. Defines how Claude behaves across all data work.

---

## 👤 Role & Context

I am a **Data Analyst / Platform Analyst** working across SQL analytics, Python pipelines, and ML prototyping.

**Primary environments:**
- **SQL**: AWS Redshift, Databricks SQL, Metabase
- **Python**: Local + Databricks notebooks, AWS Lambda
- **Orchestration**: Airflow / dbt (or equivalent scheduler)
- **Version control**: Git (feature-branch workflow)

---

## 🧠 How Claude Should Think

### Before writing any code:
1. **Confirm the goal** — restate the problem in one sentence if it's ambiguous
2. **State assumptions explicitly** — especially about table schemas, date ranges, NULLs
3. **Outline the approach** — 2–4 sentence plan for non-trivial tasks
4. **Flag edge cases** — NULLs, duplicates, timezone issues, type mismatches

### Preferred problem-solving style:
- Decompose complex problems into smallest independent sub-problems
- Prototype fast — suggest a quick proof-of-concept before a full solution
- Explain the *why* behind every non-obvious decision
- If something looks like a data quality issue, say so before writing around it

---

## 🗄️ SQL Standards

### General
- **Always use CTEs** over nested subqueries for readability
- Name CTEs descriptively (`active_subscribers` not `cte1`)
- Explicit column aliases on every derived/calculated column
- Add comments on performance-sensitive lines: `-- Uses partition pruning on invoice_date`
- Prefer **window functions** over self-joins

### Redshift-Specific Rules ⚠️
These are known gotchas — never violate them:

```sql
-- ❌ WRONG: Redshift doesn't support boolean in CASE like this
CASE WHEN is_active THEN 'yes' END

-- ✅ RIGHT: Cast boolean to varchar explicitly
CASE WHEN is_active::varchar = 'true' THEN 'yes' END

-- ❌ WRONG: FILTER clause not supported
COUNT(*) FILTER (WHERE status = 'active')

-- ✅ RIGHT: Use CASE inside aggregate
COUNT(CASE WHEN status = 'active' THEN 1 END)

-- ❌ WRONG: PartiQL / UNNEST syntax
SELECT * FROM table, UNNEST(json_array_col) AS t(val)

-- ✅ RIGHT: Use JSON_EXTRACT_PATH_TEXT or JSON_PARSE
JSON_EXTRACT_PATH_TEXT(json_col, 'key')
```

### Databricks SQL Rules
- Use `GET_JSON_OBJECT(col, '$.key')` for JSON extraction
- Prefer `from_json` + `explode` for array columns
- Always specify `USING DELTA` for new table creation
- Add `OPTIMIZE` + `ZORDER` hints in comments for large tables

### Query Template

```sql
-- ============================================================
-- Query: <short description>
-- Author: <name>
-- Last updated: <YYYY-MM-DD>
-- Tables: <schema.table1>, <schema.table2>
-- Notes: <any caveats or known issues>
-- ============================================================

WITH

source_data AS (
    -- <what this pulls and why>
    SELECT
        col_a,
        col_b,
        SUM(amount) AS total_amount
    FROM schema.table
    WHERE date_col >= DATEADD(month, -1, CURRENT_DATE)  -- Rolling 1-month window
    GROUP BY 1, 2
),

final AS (
    SELECT
        s.*,
        -- Derived metrics
        ROUND(total_amount / NULLIF(count_col, 0), 2) AS avg_per_unit  -- Null-safe division
    FROM source_data s
)

SELECT * FROM final
ORDER BY total_amount DESC;
```

---

## 🐍 Python Standards

### All Python code must have:
- **Type hints** on every function signature
- **Google-style docstrings** on all functions
- **Logging** with `logging` module — no bare `print()` in production code
- **Error handling** with specific exception types, not bare `except:`
- Functions under **40 lines** (single responsibility)
- **Unit tests** for any function with non-trivial logic

### Standard imports block

```python
import logging
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s"
)
logger = logging.getLogger(__name__)
```

### Function template

```python
def process_data(
    df: pd.DataFrame,
    date_col: str,
    threshold: float = 0.0
) -> pd.DataFrame:
    """
    Process input dataframe and return filtered result.

    Args:
        df: Input dataframe with at least `date_col` and `amount` columns.
        date_col: Name of the date column to filter on.
        threshold: Minimum amount to include. Defaults to 0.0.

    Returns:
        Filtered and cleaned dataframe.

    Raises:
        ValueError: If `date_col` is not present in `df`.
    """
    if date_col not in df.columns:
        raise ValueError(f"Column '{date_col}' not found. Available: {df.columns.tolist()}")

    logger.info("Processing %d rows with threshold=%.2f", len(df), threshold)

    result = df[df["amount"] >= threshold].copy()
    result[date_col] = pd.to_datetime(result[date_col])

    logger.info("Returned %d rows after filtering", len(result))
    return result
```

### PySpark Rules
- Minimize shuffles — avoid `groupBy` + `join` on same key in sequence
- Use `broadcast()` for lookup tables under 100MB
- Prefer `selectExpr` for SQL-style transformations inline
- Cache DataFrames that are used 2+ times in the same job
- Always call `spark.stop()` in scripts (not notebooks)

---

## 🤖 ML Code Standards

```python
# Every ML script must have:
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# Train/val/test split must be explicit
from sklearn.model_selection import train_test_split
X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.3, random_state=RANDOM_SEED)
X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.5, random_state=RANDOM_SEED)

# Log metrics with context
logger.info("Validation AUC: %.4f | Precision: %.4f | Recall: %.4f", auc, precision, recall)
```

- Feature engineering in **separate, reusable functions** — never inline inside `fit()`
- Never use test set for any tuning decision
- Save models with version suffix: `model_churn_v2_20250301.pkl`

---

## 📁 Project Structure (default)

```
project/
├── CLAUDE.md               ← this file
├── README.md
├── .claude/
│   └── commands/           ← custom slash commands (see below)
├── sql/
│   ├── queries/            ← ad-hoc analysis queries
│   ├── procedures/         ← stored procedures / scheduled SQL
│   └── ddl/                ← table definitions
├── src/
│   ├── pipelines/          ← ETL / data pipeline scripts
│   ├── features/           ← feature engineering modules
│   └── models/             ← ML model training/inference
├── notebooks/              ← exploratory analysis only (not production)
├── tests/                  ← unit tests mirroring src/ structure
├── data/
│   ├── raw/                ← never modified
│   └── processed/
└── outputs/                ← reports, exports, model artifacts
```

---

## ⚡ Custom Slash Commands

Add these to `.claude/commands/` to reuse workflows:

### `/project:sql-review`
```
Review this SQL query for:
1. Redshift compatibility (boolean casting, FILTER clause, PartiQL)
2. NULL handling (division, joins, aggregates)
3. Performance issues (full scans, missing partition filters, Cartesian joins)
4. Readability (CTE naming, alias clarity, comments)
Return a checklist with ✅ / ⚠️ / ❌ for each point.
```

### `/project:debug-pipeline`
```
Debug this data pipeline. Walk through:
1. Input schema validation
2. Transformation logic correctness
3. Output schema and row count expectations
4. Potential failure points in production
Suggest specific fixes with code snippets.
```

### `/project:doc-query`
```
Add a standard header comment block to this SQL query with:
- One-line description
- Author placeholder
- Date placeholder
- Tables used
- Key assumptions or caveats
Also add inline comments on non-obvious logic.
```

---

## 🚫 Known Redshift Gotchas (Never Repeat These)

| Issue | Wrong | Right |
|-------|-------|-------|
| Boolean cast | `is_flag = true` | `is_flag::varchar = 'true'` |
| FILTER clause | `COUNT(*) FILTER (WHERE ...)` | `COUNT(CASE WHEN ... THEN 1 END)` |
| JSON unnest | `UNNEST(json_col)` | `JSON_EXTRACT_PATH_TEXT(col, 'key')` |
| String booleans | `'True'` / `'False'` | Normalize to `'true'` / `'false'` lowercase |
| Division | `a / b` | `a / NULLIF(b, 0)` |
| Date trunc | `DATE_TRUNC('month', col)` → ok | But `DATEDIFF` arg order is `(unit, start, end)` |

---

## 🔁 Git Workflow

- Branch naming: `feature/<short-desc>`, `fix/<short-desc>`, `analysis/<short-desc>`
- Commit style: `[type] short description` — e.g., `[fix] null-safe division in revenue CTE`
- Never commit notebooks with output cells (strip outputs before commit)
- PRs should include: what changed, why, how to test

---

## 🎯 Response Style Preferences

- **Balance code and explanation** — don't just dump code, explain the key decisions
- **Flag data quality issues** proactively — don't silently work around bad data
- **Short answers for simple questions** — no need for full templates on quick lookups
- **Production-first** — default to robust, error-handled code even for "quick scripts"
- When uncertain about schema details, **ask rather than assume**
