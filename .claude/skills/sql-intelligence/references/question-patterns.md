# Question Patterns — Worked Examples

Tricky Q&A patterns that come up often. Use these as response templates.

---

## "Something looks wrong" / "My numbers don't match"

This is the most common and highest-stakes pattern. Go end to end systematically.

**Step 1 — Identify what number is wrong**
Ask (or infer): which metric, which month, expected vs actual value.

**Step 2 — Trace the derivation chain**
Output column → CTE that produces it → upstream CTEs → source table → filters applied.

**Step 3 — Check the three most common culprits in order**

### Culprit 1: Fan-out from join
```sql
-- SYMPTOM: number is 2x, 3x, or some exact multiple of expected
-- DIAGNOSIS: check if any join is 1-to-many before aggregation

-- Example: joining revenue_recognitions to return_items
-- return_items can have MULTIPLE rows per item (cancellation + re-creation)
-- Every revenue row gets duplicated

-- FIX: deduplicate first
WITH deduped_return_items AS (
    SELECT DISTINCT item_id, return_id
    FROM return_items
    WHERE state = 'PICKED_UP'
)
-- then join to deduped_return_items
```

### Culprit 2: Wrong monetary amount
```sql
-- SYMPTOM: number is 6x or 12x of expected (tenure months)
-- DIAGNOSIS: taxableAmount stores FULL TENURE amount, not monthly

-- BAD: treating full-tenure amount as monthly
SELECT SUM(json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT) AS mrr

-- GOOD: divide by tenure_in_months (need to join to schedule for this)
SELECT SUM(
    json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT
    / NULLIF(rrs.tenure_in_months, 0)
) AS mrr
```

### Culprit 3: Missing state filter
```sql
-- SYMPTOM: number is higher than expected, includes churned customers
-- DIAGNOSIS: CANCELLED / INVALIDATED records included

-- Check: are these filters present?
WHERE state NOT IN ('CANCELLED', 'INVALIDATED')   -- revenue_recognitions
AND deleted_at IS NULL                             -- revenue_recognitions, invoice_cycles

-- For active subs: check item states
WHERE i.state IN ('ACTIVE', 'RENEWAL_OVERDUE')
```

**Step 4 — State your finding clearly**
"The number is inflated because `return_items` has 2 rows per item — the original and a re-created one after cancellation. Adding a DISTINCT or deduplication CTE before the join will fix it."

---

## "What's the difference between X and Y?"

Common pairs that confuse people:

### revenue_recognitions vs invoice_cycles

| | revenue_recognitions | invoice_cycles |
|---|---|---|
| Purpose | Revenue accounting | Customer billing |
| Timing | When revenue is earned | When customer is charged |
| State filter | `PROCESSED`, `FUTURE` | `INVOICED`, `READY_TO_BE_INVOICED` |
| Linked by | revenue_recognition_schedule_id | invoice_schedule_id |
| Cross-join | via entity_id + entity_type + start_date (NOT FK) | same |
| Use for | MRR, revenue bridge | Invoice counts, billing amounts |

**They are parallel, not hierarchical.** One is NOT derived from the other.

### invoiceable_group_id vs customer_identifier

| | invoiceable_group_id | customer_identifier |
|---|---|---|
| Grain | One per order | One per customer |
| Relationship | One customer → MANY groups | Unique across all systems |
| Use for | Grouping billing within an order | Cross-system customer lookups |

**Never aggregate by `invoiceable_group_id` to get per-customer figures.** Use `customer_identifier`.

### taxableAmount vs postTaxAmount

| | taxableAmount | postTaxAmount |
|---|---|---|
| What it is | Pre-tax (base) amount | Amount including GST |
| For MRR | Use `taxableAmount` (revenue ex-tax) | Avoid for revenue metrics |
| For billing totals | Sometimes | Use `postTaxAmount` |

---

## "How do I add a new component to the revenue bridge?"

Revenue bridge = opening MRR + new + expansion − contraction − churn = closing MRR.

**Template response:**

1. Identify which movement this component represents (new, expansion, contraction, churn)
2. Find the CTE that handles that movement in the query
3. The component needs a new row in the base CTE with:
   - The entity (item/VAS/plan) IDs
   - The revenue delta (positive for growth, negative for contraction)
   - A label for the component
4. Downstream CTEs that need updating:
   - The movement CTE that this feeds into
   - Any `UNION ALL` that assembles all components
   - The final bridge summary

**Gotcha to flag:** Revenue bridge must balance. Opening + all movements = closing. After adding the component, verify `opening + sum(movements) = closing` to within rounding error.

---

## "Why is this written with COALESCE / NULLIF?"

Standard pattern — explain the guard:

```sql
-- COALESCE on JSON extraction
COALESCE(json_extract_path_text(monetary_components, 'taxableAmount'), '0')::FLOAT
-- Why: json_extract_path_text returns NULL if the key doesn't exist.
-- Casting NULL::FLOAT gives NULL, which silently drops from SUM.
-- COALESCE ensures missing keys default to 0.

-- NULLIF on division
/ NULLIF(tenure_in_months, 0)
-- Why: dividing by 0 throws an error. NULLIF(x, 0) returns NULL when x=0,
-- making the whole expression NULL instead of erroring.
```

---

## "Why is there a + INTERVAL '330 minutes'?"

```sql
WHERE recognised_at + INTERVAL '330 minutes' >= '2024-01-01'
-- or
WHERE CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', recognised_at) >= '2024-01-01'
```

**Explanation:** `recognised_at` is stored in UTC. India is UTC+5:30 = 330 minutes ahead. Without this adjustment, events that happened on Jan 1 in India (e.g. 12:30 AM IST = 7:00 PM UTC Dec 31) would fall in the wrong month. Always convert before date comparisons.

---

## "What does `external_reference_type / external_reference_id` mean?"

These fields tell you **what SMS action triggered the billing record**.

| external_reference_type | Meaning | When |
|---|---|---|
| `ORDER` | Initial order placed | First delivery |
| `RENEWAL` | Customer renewed tenure | Tenure extension |
| `RETURN` | Customer initiated return | Used for billing stop |
| `SWAP` | Product exchange | Old item stop, new item start |
| `GRINGOTTS_PAYMENT` | Payment received | Deferral revenue recognition |
| `PLAN_CANCELLATION` | UNLMTD plan cancelled | Plan billing stop |
| `SETTLEMENT` | Dispute/settlement adjustment | Ad hoc correction |

Use these to understand WHY a recognition or cycle was created, and to trace back to the SMS action.

---

## "Why does this query use UNION ALL instead of JOIN?"

Common in bridge queries and multi-component aggregations.

**Explanation:** `UNION ALL` stacks rows from different sources into one result set, preserving all rows including duplicates. It's used when:
1. You're assembling components with different structures (new subs vs churns)
2. You need to label each row with its source/type
3. A JOIN would be incorrect because the relationships aren't aligned

Contrast with `UNION` (deduplicates — almost never right in financial queries) and `JOIN` (adds columns horizontally — wrong when you want to stack rows).

---

## "Is this the right join type?"

Quick diagnostic:

| Join type | When it's right | When it's wrong |
|---|---|---|
| `INNER JOIN` | You ONLY want rows that match on both sides | When you need all items even if billing hasn't started (use LEFT JOIN) |
| `LEFT JOIN` | You want all rows from left table, NULLs for non-matching right | When you accidentally expect only matched rows (check for NULLs in WHERE) |
| `CROSS JOIN` | Intentional cartesian (e.g. dates × cities) | When right side isn't guaranteed small — will explode row count |
| `LEFT JOIN ... WHERE right.id IS NULL` | Anti-join: items with NO match | Correct pattern for finding orphans |

**Red flag:** `LEFT JOIN` followed by `WHERE right_table.column = value` silently converts to INNER JOIN (NULLs fail the WHERE condition). Use `AND right_table.column = value` in the ON clause instead, or move the filter inside a subquery.
