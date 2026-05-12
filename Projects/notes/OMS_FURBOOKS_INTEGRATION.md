# OMS (SMS) ↔ Furbooks Integration Guide

> Quick reference for cross-system data analysis, reconciliation, and debugging.

---

## 1. Architecture Overview

```
┌──────────────────────────────────────┐       Kafka        ┌──────────────────────────────────────┐
│  SMS (Subscription Management)       │ ──── events ──────▶│  Furbooks (Billing/Ledger)           │
│  DB: order_management_systems_evolve │                    │  DB: furbooks_evolve                 │
│                                      │                    │                                      │
│  Core entities:                      │                    │  Core entities:                      │
│  • orders, plans, bundles, items     │                    │  • invoiceable_groups                │
│  • returns, swaps, renewals          │                    │  • invoice_schedules, invoice_cycles │
│  • settlements, penalties            │                    │  • revenue_recognition_schedules     │
│                                      │                    │  • invoices, outstandings            │
│                                      │                    │  • journals, accounts, ledgers       │
└──────────────────────────────────────┘                    └──────────────────────────────────────┘
```

---

## 2. Cross-System Keys

SMS and Furbooks use **polymorphic references** (not hard foreign keys):

| Furbooks Column(s) | SMS Table(s) | Description |
|--------------------|--------------|-------------|
| `accountable_entity_id` + `accountable_entity_type` | `items`, `bundles`, `plans`, `attachments` | **The product being billed** — most common join |
| `invoiceable_entity_id` + `invoiceable_entity_type` | Same as above | Tree structure in `invoiceable_entity_genograms` |
| `external_reference_id` + `external_reference_type` | `orders`, `renewals`, `swaps`, `returns` | **The user action that triggered billing** |
| `user_id` | All tables | External user service ID |
| `customer_identifier` | `user_details->>'identifier'` | **Phone number — primary customer key** |
| `city_id` | Both systems | Geography for GST calculations |
| `hsn_code` | Both systems | GST product classification |
| `vertical` | Both systems | `FURNITURE` or `APPLIANCE` |

### Enum Values

| `accountable_entity_type` | Maps to SMS table |
|---------------------------|-------------------|
| `ITEM` | `items` |
| `BUNDLE` | `bundles` |
| `PLAN` | `plans` |
| `ATTACHMENT` | `attachments` |

| `external_reference_type` | Maps to SMS table |
|---------------------------|-------------------|
| `ORDER` | `orders` |
| `RENEWAL` | `renewals` |
| `SWAP` | `swaps` |
| `RETURN` | `returns` |

---

## 3. Order Flow: SMS → Furbooks

```
┌────────────────────────────────────────────────────────────────────────────────┐
│ SMS (Order Management)                                                          │
├────────────────────────────────────────────────────────────────────────────────┤
│ 1. Customer places order                                                        │
│    orders → plans → bundles → items/attachments                                 │
│                                                                                 │
│ 2. Item lifecycle:                                                              │
│    CREATED → CONFIRMED → DISPATCHED → DELIVERED → ACTIVE → [RETURNED/CANCELLED]│
│                                                                                 │
│ 3. On state transitions, SMS emits Kafka events:                                │
│    • ItemFulfilled, ItemActivated, ItemReturned                                 │
│    • OrderActivated, RenewalApplied, SwapCompleted                              │
└───────────────────────────────────┬────────────────────────────────────────────┘
                                    │ Kafka
                                    ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│ Furbooks (Billing/Ledger)                                                       │
├────────────────────────────────────────────────────────────────────────────────┤
│ 4. `events` table receives Kafka payload (stores full event data as JSONB)     │
│                                                                                 │
│ 5. Event processing creates:                                                    │
│    ┌─────────────────────────┐                                                  │
│    │ invoiceable_groups      │← One per order (customer + addresses)            │
│    │   └─ invoiceable_entity_│← Tree: plan → bundle → item                      │
│    │      genograms          │                                                  │
│    └─────────────────────────┘                                                  │
│    ┌─────────────────────────┐                                                  │
│    │ invoice_schedules       │← Billing plan for each product over tenure       │
│    │   └─ invoice_cycles     │← Monthly billing periods (soft-deleted)          │
│    └─────────────────────────┘                                                  │
│    ┌─────────────────────────┐                                                  │
│    │ revenue_recognition_    │← Rev rec schedule per product                    │
│    │ schedules               │                                                  │
│    │   └─ revenue_           │← Monthly rev rec entries                         │
│    │      recognitions       │                                                  │
│    └─────────────────────────┘                                                  │
│    ┌─────────────────────────┐                                                  │
│    │ journal_entries         │← Double-entry accounting events                  │
│    │   └─ journal_entry_     │← Grouped transactions                            │
│    │      transaction_groups │                                                  │
│    │      └─ journal_entry_  │← Individual DEBIT/CREDIT entries                 │
│    │         transactions    │                                                  │
│    └─────────────────────────┘                                                  │
│                                                                                 │
│ 6. Monthly billing run:                                                         │
│    invoice_cycles (READY_TO_BE_INVOICED) → invoices + outstandings              │
│                                                                                 │
│ 7. Payment received:                                                            │
│    payment_receipts + outstanding_settlements                                   │
│                                                                                 │
│ 8. Refund flow:                                                                 │
│    refunds → refund_initiations → refund_vouchers                               │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Common Join Patterns

### Find Furbooks billing for an SMS item

```sql
-- Invoice schedules for an item
SELECT * FROM invoice_schedules
WHERE accountable_entity_type = 'ITEM'
  AND accountable_entity_id = :sms_item_id;

-- Revenue recognitions for an item
SELECT rr.* 
FROM revenue_recognitions rr
JOIN revenue_recognition_schedules rrs ON rr.revenue_recognition_schedule_id = rrs.id
WHERE rrs.accountable_entity_type = 'ITEM'
  AND rrs.accountable_entity_id = :sms_item_id
  AND rr.deleted_at IS NULL;

-- Invoice cycles for an item
SELECT ic.* 
FROM invoice_cycles ic
JOIN invoice_schedules isch ON ic.invoice_schedule_id = isch.id
WHERE isch.accountable_entity_type = 'ITEM'
  AND isch.accountable_entity_id = :sms_item_id
  AND ic.deleted_at IS NULL;
```

### Find SMS source for Furbooks billing

```sql
-- Find which order triggered this invoice schedule
SELECT o.* 
FROM orders o
JOIN invoice_schedules isch 
  ON isch.external_reference_type = 'ORDER'
 AND isch.external_reference_id = o.id;

-- Find item details for an invoice cycle
SELECT i.* 
FROM items i
JOIN invoice_schedules isch 
  ON isch.accountable_entity_type = 'ITEM'
 AND isch.accountable_entity_id = i.id
JOIN invoice_cycles ic 
  ON ic.invoice_schedule_id = isch.id
WHERE ic.id = :invoice_cycle_id;
```

### Cross-system customer join

```sql
-- By phone number (most reliable)
SELECT *
FROM furbooks.invoices fb
JOIN sms.orders o 
  ON fb.customer_identifier = o.user_details->>'identifier';

-- By user_id
SELECT *
FROM furbooks.invoiceable_groups ig
JOIN sms.plans p 
  ON ig.user_id = p.user_id;
```

### Reconcile SMS items to Furbooks billing

```sql
-- Items with their Furbooks billing status
SELECT 
    i.id AS sms_item_id,
    i.display_id AS sms_display_id,
    i.state AS sms_state,
    i.tenure_start_date,
    i.tenure_end_date,
    isch.id AS invoice_schedule_id,
    isch.state AS schedule_state,
    COUNT(ic.id) AS total_cycles,
    SUM(CASE WHEN ic.state = 'INVOICED' THEN 1 ELSE 0 END) AS invoiced_cycles
FROM sms.items i
LEFT JOIN furbooks.invoice_schedules isch 
  ON isch.accountable_entity_type = 'ITEM'
 AND isch.accountable_entity_id = i.id
LEFT JOIN furbooks.invoice_cycles ic 
  ON ic.invoice_schedule_id = isch.id
 AND ic.deleted_at IS NULL
WHERE i.state IN ('ACTIVE', 'RENEWAL_OVERDUE')
GROUP BY 1, 2, 3, 4, 5, 6, 7;
```

---

## 5. Key Tables Quick Reference

### SMS (Source of Truth for Lifecycle)

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `orders` | Customer order | `display_id`, `state`, `user_details`, `plan_id` |
| `plans` | Subscription plan | `display_id`, `state`, `tenure_*`, `charged_till_date`, `currently_npa` |
| `bundles` | Grouped items | `display_id`, `state`, `order_id`, `plan_id` |
| `items` | Individual product | `display_id`, `state`, `tenure_*`, `fulfillment_date`, `currently_npa` |
| `returns` | Return request | `display_id`, `state`, `plan_id`, `settlement_id` |
| `renewals` | Monthly renewal | `state`, `plan_id`, `renewal_date`, `renewal_pricing_details` |
| `settlements` | Financial settlement | `state`, `type`, `originating_flow` |

### Furbooks (Source of Truth for Billing)

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `invoiceable_groups` | Customer billing group | `customer_identifier`, `user_id`, addresses |
| `invoiceable_entity_genograms` | Product tree | `invoiceable_entity_id/type`, `parent_id` |
| `invoice_schedules` | Billing plan | `accountable_entity_id/type`, `external_reference_id/type`, `state` |
| `invoice_cycles` | Monthly period | `start_date`, `end_date`, `state`, `invoice_id` |
| `invoices` | Tax invoice | `serial_code`, `issue_date`, `payment_status` |
| `outstandings` | Amount due | `state`, `outstanding_amount`, `settled_amount` |
| `revenue_recognition_schedules` | Rev rec plan | `accountable_entity_id/type`, `state` |
| `revenue_recognitions` | Monthly rev rec | `to_be_recognised_on`, `state` |

---

## 6. Monetary Components (JSONB)

Most Furbooks tables store pricing in `monetary_components`:

```json
{
  "taxableAmount": 1500.00,
  "postTaxAmount": 1770.00,
  "tax": {
    "total": 270.00,
    "cgst": 135.00,
    "sgst": 135.00,
    "igst": 0.00,
    "gstPercentage": 18.0
  },
  "damageWaiverAmount": 0.00
}
```

**Extraction:**
```sql
json_extract_path_text(monetary_components, 'taxableAmount')::DECIMAL  -- pre-tax
json_extract_path_text(monetary_components, 'postTaxAmount')::DECIMAL  -- with GST
json_extract_path_text(monetary_components, 'tax', 'total')::DECIMAL   -- tax only
```

> ⚠️ **GST Rule:** Use CGST + SGST (intra-state) OR IGST (inter-state) — never sum all three.

---

## 7. Common Gotchas

1. **Soft deletes:** `invoice_cycles` and `revenue_recognitions` use `deleted_at IS NULL`
2. **Invoice cancellation:** Check `invoices.cancelled_at IS NULL`
3. **ID spaces:** SMS and Furbooks have separate ID sequences — always join by polymorphic keys
4. **Event lag:** Furbooks billing may lag SMS state changes (Kafka processing time)
5. **Customer identifier:** Phone number format may vary — normalize before joining
6. **Vertical partitioning:** Always filter by `vertical` in both systems

---

*Last updated: 2026-03-30*
