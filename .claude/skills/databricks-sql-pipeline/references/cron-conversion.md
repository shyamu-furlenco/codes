# Cron Format Conversion: Redshift/pg_cron → Databricks Quartz

## Format Comparison

| Field | Standard cron (5-field) | Quartz cron (6-field, Databricks) |
|---|---|---|
| Seconds | *(not present)* | 0–59 |
| Minutes | 0–59 | 0–59 |
| Hours | 0–23 | 0–23 |
| Day of Month | 1–31 | 1–31 |
| Month | 1–12 or JAN-DEC | 1–12 or JAN-DEC |
| Day of Week | 0–6 (Sun=0) | 1–7 (Sun=1) or SUN-SAT |
| Year | *(not present)* | *(optional, usually omit)* |

**Rule**: Databricks Quartz = prepend `0 ` to standard cron + replace `*` in Day-of-Week with `?` when Day-of-Month is set (and vice versa).

---

## Common Conversion Examples

| Schedule | Standard Cron | Databricks Quartz |
|---|---|---|
| Every hour | `0 * * * *` | `0 0 * * * ?` |
| Every 4 hours | `0 */4 * * *` | `0 0 */4 * * ?` |
| Daily at midnight IST | `30 18 * * *` (UTC) | `0 30 18 * * ?` |
| Daily at 6 AM IST | `30 0 * * *` (UTC) | `0 30 0 * * ?` |
| Every 30 minutes | `*/30 * * * *` | `0 */30 * * * ?` |
| Every 15 minutes | `*/15 * * * *` | `0 */15 * * * ?` |
| Weekdays at 9 AM IST | `30 3 * * 1-5` (UTC) | `0 30 3 ? * MON-FRI` |
| First of month | `0 0 1 * *` | `0 0 0 1 * ?` |
| Every Sunday midnight | `0 0 * * 0` | `0 0 0 ? * SUN` |

**IST → UTC**: Subtract 5 hours 30 minutes. IST 9:00 AM = UTC 3:30 AM → `30 3 * * *`

---

## Databricks Quartz Special Characters

| Char | Meaning |
|---|---|
| `*` | Every value |
| `?` | No specific value (use in Day-of-Month OR Day-of-Week, not both) |
| `-` | Range: `MON-FRI` |
| `,` | List: `MON,WED,FRI` |
| `/` | Increment: `*/4` = every 4 |
| `L` | Last: `L` in Day-of-Month = last day of month |
| `W` | Weekday nearest to given day |
| `#` | Nth weekday: `2#1` = first Monday |

---

## Databricks Workflow Schedule YAML

```yaml
schedule:
  quartz_cron_expression: "0 30 18 * * ?"   # Daily at midnight IST (18:30 UTC)
  timezone_id: "UTC"                          # Keep UTC; Furlenco standard
```

**Important**: Set `timezone_id: "UTC"` and express the cron in UTC. Do NOT use `Asia/Kolkata` in the cron itself — always convert to UTC first for predictability.

---

## pg_cron Specific Notes

pg_cron uses standard 5-field cron. Direct conversion: prepend `0 ` and add `?` appropriately.

pg_cron job example:
```sql
SELECT cron.schedule('nightly-report', '30 18 * * *', $$CALL run_report()$$);
```

Databricks equivalent:
```yaml
schedule:
  quartz_cron_expression: "0 30 18 * * ?"
  timezone_id: "UTC"
```
