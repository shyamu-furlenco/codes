# Platform Rules Reference

## How to detect the platform

Look at the query syntax and functions:
- `json_extract_path_text(...)` → **Redshift**
- `get_json_object(...)` / `from_json(...)` / `spark.sql(...)` → **Spark / Databricks**
- `JSON_VALUE(...)` / `JSON_QUERY(...)` → **BigQuery** or **Snowflake**
- `APPROXIMATE COUNT(DISTINCT ...)` → Redshift-specific

When unsure, ask the user before assuming.

---

## Redshift Rules

### JSON Extraction
```sql
-- Correct pattern
json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT

-- With NULL safety
COALESCE(json_extract_path_text(monetary_components, 'taxableAmount'), '0')::FLOAT

-- Nested key
json_extract_path_text(monetary_components, 'tax', 'total')::FLOAT

-- WRONG: ILIKE on SUPER/JSONB columns — cast first
-- BAD:  WHERE monetary_components ILIKE '%FURLENCO%'
-- GOOD: WHERE monetary_components::VARCHAR ILIKE '%FURLENCO%'
```

### Date Handling
```sql
-- No BETWEEN for dates — use >= and <
-- BAD:  WHERE to_be_recognised_on BETWEEN '2024-01-01' AND '2024-01-31'
-- GOOD: WHERE to_be_recognised_on >= '2024-01-01' AND to_be_recognised_on < '2024-02-01'

-- UTC → IST conversion
CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', recognised_at)

-- Month truncation
DATE_TRUNC('month', to_be_recognised_on)
```

### Aggregation
```sql
-- Prefer GROUP BY over DISTINCT for aggregation
-- Use APPROXIMATE COUNT(DISTINCT x) for dashboard cardinality queries (faster, ~2% error)
-- Use COUNT(DISTINCT x) only when exact count is required

-- No FILTER clause — use CASE WHEN
-- BAD:  COUNT(*) FILTER (WHERE state = 'PROCESSED')
-- GOOD: SUM(CASE WHEN state = 'PROCESSED' THEN 1 ELSE 0 END)
```

### Performance
- Qualify columns with table alias — always
- Use explicit JOIN syntax, never comma joins
- Use CTEs, never nested subqueries in FROM
- Filter early in CTEs — reduce row count before joining
- Extract JSON in the base CTE, not inline in the final SELECT
- Avoid scanning the same large table multiple times — read once in a CTE
- Small lookup tables: consider adding `DISTKEY` or `SORTKEY` guidance in comments
- `APPROXIMATE COUNT(DISTINCT)` for dashboards; exact `COUNT(DISTINCT)` only when needed

### Booleans
Booleans stored as VARCHAR in Furlenco's Redshift:
```sql
WHERE is_active = 'true'    -- correct
WHERE is_migrated = 'false' -- correct
WHERE is_active = true      -- WRONG
```

---

## Spark / PySpark / Databricks Rules

### JSON Extraction
```python
# PySpark
from pyspark.sql.functions import get_json_object, col

df.withColumn("taxable", get_json_object("monetary_components", "$.taxableAmount").cast("double"))

# Spark SQL
SELECT get_json_object(monetary_components, '$.taxableAmount') AS taxable_amount
```

### Performance Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `df.collect()` on large DataFrame | Use `.show()`, `.take(n)`, or write to table |
| Python UDF where Spark function exists | Use `pyspark.sql.functions` native equivalents |
| DataFrame used 2+ times without cache | Add `.cache()` before the first action |
| `LATERAL VIEW EXPLODE` before filter | Apply filter first, then explode |
| Cross join where right side isn't guaranteed small | Add broadcast hint: `BROADCAST(small_table)` |
| Multiple window specs with same PARTITION/ORDER | Merge into one window CTE |

### Broadcast hint
```python
# PySpark
from pyspark.sql.functions import broadcast
df_large.join(broadcast(df_small), ...)

# Spark SQL
SELECT /*+ BROADCAST(small_table) */ ...
FROM large_table JOIN small_table ON ...
```

### Date Handling
```sql
-- Spark SQL
DATE_TRUNC('month', to_be_recognised_on)
DATE_ADD(DATE_TRUNC('month', current_date), 1)  -- next month start

-- UTC to IST
from_utc_timestamp(recognised_at, 'Asia/Kolkata')
```

---

## Universal SQL Rules (All Platforms)

### Query Structure
```sql
-- Template: filter early, extract JSON in base, join in middle, aggregate last
WITH base AS (
    SELECT
        id,
        accountable_entity_id,
        to_be_recognised_on,
        json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT AS taxable_amount
    FROM revenue_recognitions
    WHERE
        deleted_at IS NULL                          -- soft delete guard
        AND state IN ('PROCESSED', 'FUTURE')        -- state filter
        AND vertical = 'FURLENCO_RENTAL'            -- vertical filter
        AND to_be_recognised_on >= '2024-01-01'     -- date filter EARLY
        AND to_be_recognised_on < '2024-02-01'
),
aggregated AS (
    SELECT
        DATE_TRUNC('month', to_be_recognised_on) AS month,
        SUM(taxable_amount) AS mrr
    FROM base
    GROUP BY 1
)
SELECT * FROM aggregated ORDER BY month
```

### Mandatory Guards

| Situation | Required guard |
|---|---|
| `revenue_recognitions` | `deleted_at IS NULL` |
| `invoice_cycles` | `deleted_at IS NULL` |
| Any monetary JSON | `COALESCE(..., '0')::FLOAT` or `::FLOAT` with NULL awareness |
| Division | `NULLIF(denominator, 0)` to prevent divide-by-zero |
| UTC timestamp as date | Convert to IST before date comparison |
| Furlenco revenue | `vertical = 'FURLENCO_RENTAL'` |

### Common Pitfalls

**Fan-out on joins:** Many-to-many joins silently duplicate rows before aggregation. Check join cardinality — is it truly 1:1 or 1:many? If many, aggregate first then join, or use EXISTS/IN instead.

**Wrong monthly division:** `revenue_recognitions.monetary_components.taxableAmount` stores the FULL tenure amount, not monthly. Divide by `tenure_in_months` for monthly figures. ONESHOT recognitions should usually be excluded from MRR.

**Return cancellation parallel cycles:** When a return is cancelled, Furbooks creates a new recognition cycle alongside the original. Don't double-count — filter to the latest or use `deleted_at IS NULL` carefully.

**Furbooks lag:** Furbooks lags SMS by hours (async Kafka). Don't join SMS lifecycle state with Furbooks billing and expect real-time alignment.

**is_migrated filter:** Migrated records from legacy systems can distort counts. Filter `is_migrated = 'false'` when analyzing current-state data unless migration history is the point.

---

## State Filters Quick Reference

| Context | Filter |
|---|---|
| MRR / Revenue | `state IN ('PROCESSED', 'FUTURE') AND deleted_at IS NULL` |
| Billing | `state IN ('INVOICED', 'READY_TO_BE_INVOICED') AND deleted_at IS NULL` |
| Outstandings | `state = 'TO_BE_SETTLED'` |
| Active subscriptions | `state IN ('ACTIVE', 'RENEWAL_OVERDUE')` |
| Completed returns | `state = 'COMPLETED'` |
| Valid schedules | `state IN ('STARTED', 'COMPLETED')` |

---

## Tax Rules

- Intra-state transaction: CGST + SGST (never IGST)
- Inter-state transaction: IGST only (never CGST/SGST)
- **NEVER sum CGST + SGST + IGST** — you'll double-count
- Standard rate: 18% (9% CGST + 9% SGST, or 18% IGST)
- Furbooks rates stored as decimals: 0.09 = 9%
- SMS rates stored as percentages: 9.00 = 9%
