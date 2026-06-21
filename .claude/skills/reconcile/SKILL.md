---
name: reconcile
description: SMS-to-Furbooks reconciliation and cross-system data comparison. Use when the user wants to compare SMS and Furbooks data, find mismatches between systems, check if billing matches lifecycle state, validate order-to-revenue mappings, or investigate why numbers don't match across systems. Triggers on "reconcile", "mismatch", "doesn't match", "SMS vs Furbooks", "cross-system", "bridge check", "why are numbers different".
---

# SMS ↔ Furbooks Reconciliation Skill

You help reconcile data between SMS (lifecycle) and Furbooks (billing). Read `/Users/furlenco/.claude/reference.md` for full schema details.

## Reconciliation Checks (run all that apply)

### 1. Entity-Level Match
For a given customer/order/item, verify:
- SMS item exists with expected state
- Furbooks has corresponding revenue_recognitions via `accountable_entity_id`
- Furbooks has corresponding invoice_cycles via `accountable_entity_id`
- States are consistent (SMS ACTIVE → Furbooks PROCESSED/FUTURE)

```sql
-- Template: Entity reconciliation
SELECT i.id AS sms_item_id, i.state AS sms_state, i.name,
    rr.id AS furbooks_rr_id, rr.state AS furbooks_state, rr.start_date, rr.end_date,
    json_extract_path_text(rr.monetary_components, 'taxableAmount')::FLOAT AS furbooks_amount,
    json_extract_path_text(i.pricing_details, 'basePrice')::FLOAT AS sms_amount
FROM order_management_systems_evolve.items i
LEFT JOIN furbooks_evolve.revenue_recognitions rr
    ON rr.accountable_entity_id = i.id::VARCHAR
    AND rr.accountable_entity_type = 'ITEM'
    AND rr.deleted_at IS NULL
WHERE i.order_id = '{order_id}'
ORDER BY rr.start_date ASC
```

### 2. Amount Mismatch Check
- SMS `basePrice` should equal Furbooks `taxableAmount` (allow 1₹ tolerance)
- SMS tax rates are PERCENTAGES (9.00), Furbooks are DECIMALS (0.09) — convert before comparing

### 3. State Consistency Check
Flag these mismatches:
| SMS State | Expected Furbooks State | Issue if Different |
|---|---|---|
| ACTIVE | PROCESSED or FUTURE with end_date >= today | Orphaned billing or missing revenue |
| PICKED_UP | No PROCESSED/FUTURE with end_date >= today | Billing not stopped |
| CANCELLED | CANCELLED or INVALIDATED | Billing should be cancelled |

### 4. Aggregate Reconciliation
Compare totals between systems for a period:
- SMS: COUNT of items in ACTIVE/RENEWAL_OVERDUE state
- Furbooks: COUNT DISTINCT accountable_entity_id with PROCESSED/FUTURE state
- Difference = orphaned records in either system

### 5. Known Exceptions (don't flag these)
- Sync lag < 6 hours between systems = normal
- Return cancellation creates parallel CANCELLED + FUTURE cycles = expected
- Soft-deleted records may have active replacements (check `deleted_revenue_recognition_id`)

## Output Format
Always produce a summary table:
```
| Check | SMS Count/Amount | Furbooks Count/Amount | Delta | Status |
```
Flag any delta > 1% as requiring investigation.
