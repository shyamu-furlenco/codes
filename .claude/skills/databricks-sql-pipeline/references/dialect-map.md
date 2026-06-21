# Redshift → Databricks SQL Dialect Map

## Table of Contents
1. Date & Time Functions
2. String Functions
3. Numeric / Math Functions
4. Conditional / NULL Functions
5. Aggregate & Window Functions
6. Data Types
7. DDL Constructs (to drop)
8. DML Differences
9. System / Metadata Functions

---

## 1. Date & Time Functions

| Redshift | Databricks SQL | Notes |
|---|---|---|
| `GETDATE()` | `CURRENT_TIMESTAMP()` | |
| `SYSDATE` | `CURRENT_TIMESTAMP()` | |
| `CURRENT_DATE` | `CURRENT_DATE()` | Add parens |
| `DATEADD(part, n, col)` | `DATEADD(part, n, col)` | Same syntax ✓ |
| `DATEDIFF(part, start, end)` | `DATEDIFF(part, start, end)` | Same syntax ✓ |
| `DATE_TRUNC('month', col)` | `DATE_TRUNC('month', col)` | Same ✓ |
| `EXTRACT(DOW FROM col)` | `DAYOFWEEK(col)` | Returns 1=Sun in both |
| `TO_CHAR(col, 'YYYY-MM-DD')` | `DATE_FORMAT(col, 'yyyy-MM-dd')` | Format string changes: `YYYY`→`yyyy`, `MM`→`MM`, `DD`→`dd`, `HH24`→`HH`, `MI`→`mm`, `SS`→`ss` |
| `TO_DATE(str, fmt)` | `TO_DATE(str, fmt)` | Same but use Java format |
| `TRUNC(date)` | `DATE_TRUNC('day', date)` | |
| `ADD_MONTHS(date, n)` | `ADD_MONTHS(date, n)` | Same ✓ |
| `LAST_DAY(date)` | `LAST_DAY(date)` | Same ✓ |
| `MONTHS_BETWEEN(a, b)` | `MONTHS_BETWEEN(a, b)` | Same ✓ |
| `INTERVAL '3 days'` | `INTERVAL 3 DAYS` | Drop quotes |

---

## 2. String Functions

| Redshift | Databricks SQL | Notes |
|---|---|---|
| `LEN(col)` | `LENGTH(col)` | |
| `CHARINDEX(substr, str)` | `INSTR(str, substr)` | Argument order flips |
| `SUBSTRING(str, pos, len)` | `SUBSTRING(str, pos, len)` | Same ✓ |
| `LEFT(str, n)` | `LEFT(str, n)` | Same ✓ |
| `RIGHT(str, n)` | `RIGHT(str, n)` | Same ✓ |
| `LTRIM(str)` | `LTRIM(str)` | Same ✓ |
| `RTRIM(str)` | `RTRIM(str)` | Same ✓ |
| `BTRIM(str)` | `TRIM(str)` | |
| `REGEXP_REPLACE(str, pat, repl)` | `REGEXP_REPLACE(str, pat, repl)` | Same ✓ |
| `REGEXP_SUBSTR(str, pat)` | `REGEXP_EXTRACT(str, pat, 0)` | |
| `SPLIT_PART(str, delim, n)` | `SPLIT_PART(str, delim, n)` | Same ✓ |
| `str1 \|\| str2` | `CONCAT(str1, str2)` or `str1 \|\| str2` | Both work |
| `QUOTE_LITERAL(str)` | No direct equivalent — use `CONCAT("'", str, "'")` | |
| `INITCAP(str)` | `INITCAP(str)` | Same ✓ |
| `TO_HEX(int)` | `HEX(int)` | |
| `STRTOL(str, base)` | No direct equivalent — use UDF | Flag for manual |

---

## 3. Numeric / Math Functions

| Redshift | Databricks SQL | Notes |
|---|---|---|
| `ROUND(n, d)` | `ROUND(n, d)` | Same ✓ |
| `TRUNC(n, d)` | `TRUNCATE(n, d)` | Note: `TRUNC` on a number (not date) |
| `MOD(n, m)` | `MOD(n, m)` or `n % m` | Same ✓ |
| `POWER(base, exp)` | `POWER(base, exp)` | Same ✓ |
| `LOG(n)` | `LOG10(n)` | Redshift LOG = log base 10 |
| `LN(n)` | `LN(n)` | Same ✓ |
| `RANDOM()` | `RAND()` | |
| `CHECKSUM(col)` | `HASH(col)` | Different algorithm — not interchangeable for value comparison |

---

## 4. Conditional / NULL Functions

| Redshift | Databricks SQL | Notes |
|---|---|---|
| `NVL(a, b)` | `COALESCE(a, b)` | |
| `NVL2(a, b, c)` | `CASE WHEN a IS NOT NULL THEN b ELSE c END` | |
| `ISNULL(a, b)` | `COALESCE(a, b)` | |
| `NULLIF(a, b)` | `NULLIF(a, b)` | Same ✓ |
| `DECODE(col, v1,r1, v2,r2, default)` | `CASE WHEN col=v1 THEN r1 WHEN col=v2 THEN r2 ELSE default END` | |
| `ZEROIFNULL(col)` | `COALESCE(col, 0)` | |
| `IIF(cond, t, f)` | `IF(cond, t, f)` or `CASE WHEN cond THEN t ELSE f END` | |
| `GREATEST(a,b,c)` | `GREATEST(a,b,c)` | Same ✓ |
| `LEAST(a,b,c)` | `LEAST(a,b,c)` | Same ✓ |

---

## 5. Aggregate & Window Functions

| Redshift | Databricks SQL | Notes |
|---|---|---|
| `LISTAGG(col, ',') WITHIN GROUP (ORDER BY x)` | `array_join(collect_list(col), ',')` | No order guarantee in collect_list; for ordered: use `array_join(array_sort(collect_list(col)), ',')` |
| `MEDIAN(col)` | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY col)` | |
| `PERCENTILE_CONT(p) WITHIN GROUP (ORDER BY col)` | Same ✓ | |
| `APPROXIMATE COUNT(DISTINCT col)` | `APPROX_COUNT_DISTINCT(col)` | |
| `COUNT(DISTINCT col)` | `COUNT(DISTINCT col)` | Same ✓ |
| `STDDEV(col)` | `STDDEV(col)` | Same ✓ |
| `VARIANCE(col)` | `VARIANCE(col)` | Same ✓ |
| `RATIO_TO_REPORT(col) OVER (...)` | `col / SUM(col) OVER (...)` | |
| `RANK()`, `DENSE_RANK()`, `ROW_NUMBER()` | Same ✓ | |
| `LAG()`, `LEAD()` | Same ✓ | |
| `FIRST_VALUE()`, `LAST_VALUE()` | Same ✓ | |
| `CUME_DIST()`, `PERCENT_RANK()` | Same ✓ | |

---

## 6. Data Types

| Redshift Type | Databricks Type | Notes |
|---|---|---|
| `VARCHAR(n)` | `STRING` | Databricks STRING is unbounded |
| `VARCHAR(MAX)` | `STRING` | |
| `NVARCHAR(n)` | `STRING` | |
| `CHAR(n)` | `CHAR(n)` or `STRING` | |
| `TEXT` | `STRING` | |
| `SMALLINT` | `SMALLINT` | Same ✓ |
| `INTEGER` / `INT` | `INT` | Same ✓ |
| `BIGINT` | `BIGINT` | Same ✓ |
| `DECIMAL(p,s)` / `NUMERIC(p,s)` | `DECIMAL(p,s)` | Same ✓ |
| `REAL` | `FLOAT` | |
| `DOUBLE PRECISION` | `DOUBLE` | |
| `FLOAT` | `FLOAT` or `DOUBLE` | Check precision requirement |
| `BOOLEAN` | `BOOLEAN` | Note: Redshift BOOLEAN stored as INT — spot-check values |
| `DATE` | `DATE` | Same ✓ |
| `TIMESTAMP` | `TIMESTAMP` | Same ✓ |
| `TIMESTAMPTZ` | `TIMESTAMP` | Databricks stores in UTC; apply IST offset if needed |
| `TIME` | `STRING` or `TIMESTAMP` | No TIME type in Databricks |
| `INTERVAL` | Use `DATEADD`/arithmetic | No INTERVAL type |
| `SUPER` | `VARIANT` | Databricks semi-structured |
| `HLLSKETCH` | No equivalent — flag for manual | |
| `GEOMETRY` | No equivalent — flag for manual | |

---

## 7. DDL Constructs to Drop (Redshift-only)

These have no Databricks equivalent. **Remove them silently** and add a comment:

```sql
-- [REMOVED] Redshift-only DDL: DISTKEY, SORTKEY, ENCODE, DISTSTYLE
```

| Remove | Reason |
|---|---|
| `DISTKEY(col)` | Databricks handles distribution automatically |
| `DISTSTYLE ALL / KEY / EVEN` | Same |
| `SORTKEY(col)` | Use `ZORDER BY` in OPTIMIZE instead |
| `ENCODE type` | Compression is automatic in Delta |
| `BACKUP YES/NO` | |
| `MAXVARCHAR` | |
| `COMPOUND SORTKEY` | |
| `INTERLEAVED SORTKEY` | |

---

## 8. DML Differences

| Pattern | Redshift | Databricks |
|---|---|---|
| Upsert | `BEGIN; DELETE WHERE ...; INSERT ...; COMMIT;` | `MERGE INTO target USING source ON key WHEN MATCHED THEN UPDATE WHEN NOT MATCHED THEN INSERT` |
| Update from join | `UPDATE t SET col = s.val FROM source s WHERE t.id = s.id` | `MERGE INTO` or `UPDATE t SET col = (SELECT val FROM source s WHERE t.id = s.id)` |
| Delete with join | `DELETE FROM t USING s WHERE t.id = s.id` | `DELETE FROM t WHERE id IN (SELECT id FROM s ...)` |
| `INSERT INTO ... VALUES (...)` | Standard | Same ✓ |
| `SELECT INTO` | `SELECT ... INTO newtable FROM ...` | `CREATE TABLE newtable AS SELECT ... FROM ...` |
| `COPY` (S3 load) | Redshift COPY command | `COPY INTO` (Databricks) or `CREATE TABLE ... LOCATION` |
| Temp tables | `CREATE TEMP TABLE #foo AS ...` | `CREATE OR REPLACE TEMP VIEW foo AS ...` |
| Transactions | `BEGIN; ...; COMMIT;` | Remove — Delta auto-commits; use `MERGE` for atomicity |

---

## 9. System / Metadata Functions

| Redshift | Databricks | Notes |
|---|---|---|
| `PG_LAST_QUERY_ID()` | No equivalent | Remove |
| `PG_LAST_COPY_ID()` | No equivalent | Remove |
| `current_user` | `CURRENT_USER()` | |
| `session_user` | `CURRENT_USER()` | |
| `VERSION()` | `SELECT version()` | |
| `PG_TABLE_DEF` | `DESCRIBE TABLE` or `information_schema.columns` | |
| `SVV_TABLES` | `information_schema.tables` or `SHOW TABLES` | |
| `STL_LOAD_ERRORS` | Databricks event log / `system.access.audit` | |
| `information_schema.*` | `system.information_schema.*` in Unity Catalog | Prefix with `system.` |
