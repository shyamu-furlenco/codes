# Redshift → Databricks Data Type Reference

## Type Compatibility Matrix

| Redshift Type | Databricks Type | Compatibility | Action |
|---|---|---|---|
| VARCHAR(n) | STRING | ✅ Safe | Auto-convert |
| VARCHAR(MAX) | STRING | ✅ Safe | Auto-convert |
| NVARCHAR(n) | STRING | ✅ Safe | Auto-convert |
| CHAR(n) | CHAR(n) | ✅ Safe | Keep |
| TEXT | STRING | ✅ Safe | Auto-convert |
| SMALLINT (INT2) | SMALLINT | ✅ Safe | Keep |
| INTEGER / INT (INT4) | INT | ✅ Safe | Keep |
| BIGINT (INT8) | BIGINT | ✅ Safe | Keep |
| DECIMAL(p,s) | DECIMAL(p,s) | ✅ Safe | Keep |
| NUMERIC(p,s) | DECIMAL(p,s) | ✅ Safe | Rename |
| REAL (FLOAT4) | FLOAT | ✅ Safe | Auto-convert |
| DOUBLE PRECISION (FLOAT8) | DOUBLE | ✅ Safe | Auto-convert |
| FLOAT | DOUBLE | ⚠ Check precision | Auto-convert, verify |
| BOOLEAN | BOOLEAN | ⚠ Spot-check | Redshift stores as INT internally |
| DATE | DATE | ✅ Safe | Keep |
| TIMESTAMP | TIMESTAMP | ✅ Safe | Keep |
| TIMESTAMPTZ | TIMESTAMP | ⚠ TZ warning | Databricks = UTC. Add IST +5:30 offset if needed |
| TIME | STRING | ⚠ Manual | No TIME type in Databricks |
| TIMEZONEONE | STRING | ⚠ Manual | No equivalent |
| INTERVAL | Use arithmetic | ⚠ Manual | Rewrite to DATEADD/subtraction |
| SUPER | VARIANT | ⚠ Check queries | Semi-structured; JSON path syntax differs |
| HLLSKETCH | — | ❌ No equivalent | Flag for manual — use APPROX_COUNT_DISTINCT |
| GEOMETRY | — | ❌ No equivalent | Flag for manual |
| VARBYTE | BINARY | ⚠ Check | |

---

## TIMESTAMPTZ / IST Handling

Furlenco context: Databricks stores all timestamps in UTC. Redshift TIMESTAMPTZ also stores UTC but displays in session timezone.

When migrating TIMESTAMPTZ columns to Databricks:
```sql
-- If original Redshift query used TIMESTAMPTZ and displayed in IST:
-- Redshift: SELECT event_time FROM events  -- showed IST automatically
-- Databricks equivalent:
SELECT CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', event_time) AS event_time_ist
FROM events
```

For date truncation with IST:
```sql
-- Redshift (session TZ = IST)
DATE_TRUNC('day', event_time)

-- Databricks (explicit IST)
DATE_TRUNC('day', CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', event_time))
```

---

## BOOLEAN Edge Case

Redshift stores BOOLEAN as INT1 internally. Some Redshift tables may have a `BOOLEAN` column that was inserted as 0/1 integers.

Validation check:
```sql
SELECT DISTINCT <bool_col> FROM <table> LIMIT 10;
```
- If values are `true`/`false` → compatible
- If values are `0`/`1` → may need `CAST(col AS BOOLEAN)` in Databricks

---

## DECIMAL Precision Warning

Redshift DECIMAL max precision: 38. Databricks DECIMAL max precision: 38.
No issue for standard financial amounts. Flag if precision > 18 for extra validation.
