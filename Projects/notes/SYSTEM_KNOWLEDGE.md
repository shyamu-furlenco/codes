# Furlenco System Knowledge Base

> Comprehensive reference for SMS (Subscription Management) and Furbooks (Billing/Ledger) systems.
> Use this as context for data analysis, debugging, and cross-system reconciliation.

---

## Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [SMS — Subscription Management System](#2-sms--subscription-management-system)
3. [Furbooks — Billing & Ledger System](#3-furbooks--billing--ledger-system)
4. [Cross-System Integration](#4-cross-system-integration)
5. [Common Query Patterns](#5-common-query-patterns)
6. [Gotchas & Edge Cases](#6-gotchas--edge-cases)

---

## 1. Architecture Overview

```
┌──────────────────────────────────────┐       Kafka        ┌──────────────────────────────────────┐
│  SMS (Subscription Management)       │ ──── events ──────▶│  Furbooks (Billing/Ledger)           │
│  DB: order_management_systems_evolve │                    │  DB: furbooks_evolve                 │
│                                      │                    │                                      │
│  Source of truth for:                │                    │  Source of truth for:                │
│  • Product lifecycle                 │                    │  • Invoices & billing                │
│  • Tenure & state                    │                    │  • Revenue recognition               │
│  • User actions (orders, swaps)      │                    │  • Outstandings & settlements        │
│                                      │                    │  • Double-entry accounting           │
└──────────────────────────────────────┘                    └──────────────────────────────────────┘
```

**Tech Stack:** Java 17, Spring Boot, PostgreSQL, Kafka, Quartz jobs, Flyway migrations

**External Systems:**
- **Gringotts**: Payment gateway
- **Garuda**: Logistics & fulfillment
- **Flash**: Customer communications
- **Prava**: Product catalog
- **WMS**: Warehouse management

---

## 2. SMS — Subscription Management System

### 2.1 Core Entity Hierarchy

```
orders (user action)
  └─→ plans (subscription container)
       ├─→ bundles (product groups)
       │    └─→ items (individual products)
       ├─→ items (standalone products)
       └─→ attachments (accessories)
```

### 2.2 Key Entities

| Entity | Purpose | Key Fields |
|--------|---------|------------|
| `orders` | Customer order | `display_id`, `state`, `user_details`, `plan_id` |
| `plans` | Subscription plan | `tenure_in_months`, `tenure_start_date`, `tenure_end_date`, `charged_till_date`, `currently_npa` |
| `bundles` | Grouped items | `order_id`, `plan_id`, `state` |
| `items` | Individual product | `state`, `fulfillment_date`, `activation_date`, `tenure_*`, `currently_npa` |
| `returns` | Return request | `plan_id`, `settlement_id`, `state` |
| `swaps` | Product exchange | `state`, swap_pairs for old↔new mapping |
| `renewals` | Tenure extension | `plan_id`, `renewal_date`, `state` |
| `settlements` | Financial settlement | `type`, `originating_flow`, `linked_user_action_*` |
| `penalties` | Charges (damage, MTP) | `product_entity_id/type`, `state` |

### 2.3 Product State Machine

```
CREATED → CONFIRMED → DISPATCHED → DELIVERED → ACTIVE
                                                  │
                    ┌─────────────────────────────┤
                    ▼                             ▼
            RENEWAL_OVERDUE ──────────────→ RETURNED/CANCELLED
                    │
                    ▼
                   NPA
```

**Key States:**
- `ACTIVE`: Product in use, tenure running
- `RENEWAL_OVERDUE`: Tenure ended, not renewed/returned
- `NPA` (Non-Performing Asset): Overdue beyond threshold, flagged for collections

### 2.4 Critical Date Fields

| Field | Description |
|-------|-------------|
| `tenure_start_date` | When tenure begins (usually activation date) |
| `tenure_end_date` | When tenure is supposed to end |
| `charged_till_date` | Billing watermark — up to which date customer has been charged |
| `activation_date` | When product was activated after delivery |
| `fulfillment_date` | Actual delivery date |
| `renewal_overdue_cycle_start_date` | When overdue period started |

**Tenure Rule:** `tenure_end_date = tenure_start_date + tenure_in_months`

### 2.5 Event-Driven Architecture

SMS uses events for all state changes:

```
Event (e.g., OrderDeliveryMarkedEvent)
  │
  ▼
EventHandler (validates, transitions state)
  │
  ▼
Side Effects (async operations)
  ├─→ NOTIFY_FURBOOKS_* (accounting)
  ├─→ SEND_COMMUNICATION (customer notification)
  ├─→ CREATE_VISIT (logistics)
  └─→ ACTIVATE_PRODUCT (state change)
```

### 2.6 Key SMS Events → Furbooks

| SMS Event | Furbooks Action |
|-----------|-----------------|
| `NOTIFY_FURBOOKS_OF_ORDER` | Create accounting entries, invoice/rev-rec schedules |
| `NOTIFY_FURBOOKS_OF_ORDER_ACTIVATION` | Start revenue recognition clock |
| `NOTIFY_FURBOOKS_OF_RENEWAL` | Update billing schedules |
| `NOTIFY_FURBOOKS_OF_SWAP_PAIR_FULFILLED` | Transfer deferred revenue |
| `NOTIFY_FURBOOKS_OF_RETURN` | Stop rev-rec, settle accounts |

### 2.7 Swaps

**Swap = exchange old products (SwapOut) for new products (SwapIn)**

```
Swap (user action)
  └─→ SwapPairs (1:1 exchanges)
       ├─→ SwapOut products (to be returned)
       └─→ SwapIn products (to be delivered)
```

**Tenure Handling:**
- SwapOut: Tenure truncated to current cycle end
- SwapIn: Gets remaining tenure from SwapOut
- Original dates stored in `original_tenure_start_date`, `original_tenure_end_date`

**Types:** Upgrade (payment required), Downgrade (no payment), Like-for-Like

---

## 3. Furbooks — Billing & Ledger System

### 3.1 Core Entity Hierarchy

```
invoiceable_groups (customer billing group)
  ├─→ invoiceable_entity_genograms (product tree: plan→bundle→item)
  ├─→ invoice_schedules (billing plan per product)
  │    └─→ invoice_cycles (monthly periods)
  │         └─→ invoices
  │              └─→ outstandings
  └─→ revenue_recognition_schedules
       └─→ revenue_recognitions (monthly rev-rec)
```

### 3.2 Invoice Generation Flow

```
1. Quartz Job: InvoiceCreationJob
   │
   ▼
2. Find invoice_cycles WHERE state = 'READY_TO_BE_INVOICED'
   │
   ▼
3. Dispatch InvoiceCreationEvent per group
   │
   ▼
4. InvoiceCreationEventHandler:
   ├─→ Generate serial code (DocumentSequencingService)
   ├─→ Build InvoiceEntity with line items
   ├─→ Mark cycles as INVOICED
   └─→ Create outstandings
   │
   ▼
5. InvoicePdfGenerationJob (async)
   └─→ Generate PDF, upload to S3
```

**Serial Code Format:** `{cityCode}{FY}{verticalCode}{docCode}{sequence:07d}`
Example: `BLR2025-26FLI0000001`

### 3.3 Revenue Recognition Flow

```
1. Event-driven: REVENUE_RECOGNITION_SCHEDULE_STARTED
   │
   ▼
2. Create RevenueRecognitionSchedule + RevenueRecognitions
   (ONESHOT = 1 RR, MONTHLY = N RRs)
   │
   ▼
3. Daily Job: RevenueRecognitionJob
   │
   ▼
4. Find FUTURE RRs WHERE to_be_recognised_on <= TODAY
   │
   ▼
5. Mark RR as PROCESSED
   │
   ▼
6. Mark linked invoice_cycles as READY_TO_BE_INVOICED
```

**States:** FUTURE → PROCESSED (also ON_HOLD, CANCELLED, INVALIDATED)

### 3.4 Journal Entry (Double-Entry Accounting)

```
Event (from SMS)
  │
  ▼
EventHandler → JournalEntryBuilder
  │
  ▼
JournalEntryEntity
  └─→ JournalEntryTransactionGroups
       └─→ JournalEntryTransactions (DEBIT/CREDIT)
            └─→ AccountEntity
```

**Validation:** Total DEBITS = Total CREDITS (at entry AND group level)

**Example Transaction Group (Advance Payment):**
- DEBIT: Cash Account (total payment)
- CREDIT: Deferred Revenue (taxable amount)
- CREDIT: Deferred GST (tax components)

### 3.5 Outstanding Settlement

```
Invoice Generated
  │
  ▼
Outstanding Created (state: TO_BE_SETTLED)
  │
  ├─→ Payment Received
  │    └─→ OutstandingSettlement (FIFO allocation)
  │         └─→ state: SETTLEMENT_IN_PROGRESS or SETTLED
  │
  └─→ Waiver Issued
       └─→ CreditNote + Settlement
```

**States:** TO_BE_SETTLED → SETTLEMENT_IN_PROGRESS → SETTLED

**FIFO Settlement:** When payment < total outstanding, oldest outstanding settled first

### 3.6 Key Furbooks Tables

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `invoiceable_groups` | Customer billing group | `customer_identifier`, `user_id`, addresses |
| `invoiceable_entity_genograms` | Product tree | `invoiceable_entity_id/type`, `parent_id` |
| `invoice_schedules` | Billing plan | `accountable_entity_id/type`, `external_reference_id/type`, `state` |
| `invoice_cycles` | Monthly period | `start_date`, `end_date`, `state`, `invoice_id` |
| `invoices` | Tax invoice | `serial_code`, `issue_date`, `payment_status` |
| `outstandings` | Amount due | `state`, `outstanding_amount`, `settled_amount` |
| `revenue_recognition_schedules` | Rev-rec plan | `accountable_entity_id/type`, `state` |
| `revenue_recognitions` | Monthly rev-rec | `to_be_recognised_on`, `state` |
| `journal_entries` | Accounting entry | `event_id`, `ledger_id` |
| `ledgers` | Customer ledger | 1 per customer per vertical |

---

## 4. Cross-System Integration

### 4.1 Polymorphic Keys (No Hard FKs)

| Furbooks Column(s) | SMS Table(s) | Description |
|--------------------|--------------|-------------|
| `accountable_entity_id` + `accountable_entity_type` | `items`, `bundles`, `plans`, `attachments` | **Product being billed** |
| `invoiceable_entity_id` + `invoiceable_entity_type` | Same as above | Product tree in genograms |
| `external_reference_id` + `external_reference_type` | `orders`, `renewals`, `swaps`, `returns` | **User action that triggered billing** |
| `user_id` | All tables | External user service ID |
| `customer_identifier` | `user_details->>'identifier'` | **Phone number — primary customer key** |
| `city_id` | Both systems | Geography for GST |
| `hsn_code` | Both systems | GST product classification |
| `vertical` | Both systems | `FURNITURE` or `APPLIANCE` |

### 4.2 Enum Mappings

| `accountable_entity_type` | SMS Table |
|---------------------------|-----------|
| `ITEM` | `items` |
| `BUNDLE` | `bundles` |
| `PLAN` | `plans` |
| `ATTACHMENT` | `attachments` |

| `external_reference_type` | SMS Table |
|---------------------------|-----------|
| `ORDER` | `orders` |
| `RENEWAL` | `renewals` |
| `SWAP` | `swaps` |
| `RETURN` | `returns` |

### 4.3 Data Flow

```
SMS State Change (e.g., item activated)
  │
  ▼
Side Effect: NOTIFY_FURBOOKS_*
  │
  ▼
Kafka Event Published
  │
  ▼
Furbooks EventsController receives event
  │
  ▼
EventHandler processes:
  ├─→ Creates/updates invoice_schedules
  ├─→ Creates/updates revenue_recognition_schedules
  ├─→ Creates journal_entries
  └─→ Updates outstandings
```

---

## 5. Common Query Patterns

### 5.1 Find Furbooks Billing for SMS Item

```sql
-- Invoice schedules
SELECT * FROM invoice_schedules
WHERE accountable_entity_type = 'ITEM'
  AND accountable_entity_id = :sms_item_id;

-- Revenue recognitions
SELECT rr.* 
FROM revenue_recognitions rr
JOIN revenue_recognition_schedules rrs ON rr.revenue_recognition_schedule_id = rrs.id
WHERE rrs.accountable_entity_type = 'ITEM'
  AND rrs.accountable_entity_id = :sms_item_id
  AND rr.deleted_at IS NULL;

-- Invoice cycles
SELECT ic.* 
FROM invoice_cycles ic
JOIN invoice_schedules isch ON ic.invoice_schedule_id = isch.id
WHERE isch.accountable_entity_type = 'ITEM'
  AND isch.accountable_entity_id = :sms_item_id
  AND ic.deleted_at IS NULL;
```

### 5.2 Find SMS Source for Furbooks Billing

```sql
-- Order that triggered invoice schedule
SELECT o.* 
FROM orders o
JOIN invoice_schedules isch 
  ON isch.external_reference_type = 'ORDER'
 AND isch.external_reference_id = o.id;

-- Item for an invoice cycle
SELECT i.* 
FROM items i
JOIN invoice_schedules isch 
  ON isch.accountable_entity_type = 'ITEM'
 AND isch.accountable_entity_id = i.id
JOIN invoice_cycles ic ON ic.invoice_schedule_id = isch.id
WHERE ic.id = :invoice_cycle_id;
```

### 5.3 Cross-System Customer Join

```sql
-- By phone number (most reliable)
SELECT *
FROM furbooks.invoices fb
JOIN sms.orders o 
  ON fb.customer_identifier = o.user_details->>'identifier';

-- By user_id
SELECT *
FROM furbooks.invoiceable_groups ig
JOIN sms.plans p ON ig.user_id = p.user_id;
```

### 5.4 Reconcile Items to Billing

```sql
SELECT 
    i.id AS sms_item_id,
    i.display_id,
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

### 5.5 Monetary Components Extraction

```sql
-- JSONB structure
json_extract_path_text(monetary_components, 'taxableAmount')::DECIMAL  -- pre-tax
json_extract_path_text(monetary_components, 'postTaxAmount')::DECIMAL  -- with GST
json_extract_path_text(monetary_components, 'tax', 'total')::DECIMAL   -- tax only
json_extract_path_text(monetary_components, 'tax', 'cgst')::DECIMAL
json_extract_path_text(monetary_components, 'tax', 'sgst')::DECIMAL
json_extract_path_text(monetary_components, 'tax', 'igst')::DECIMAL
```

---

## 6. Gotchas & Edge Cases

### 6.1 Soft Deletes
- `invoice_cycles`: Check `deleted_at IS NULL`
- `revenue_recognitions`: Check `deleted_at IS NULL`
- `invoices`: Check `cancelled_at IS NULL`

### 6.2 ID Spaces
- SMS and Furbooks have **separate ID sequences**
- Never assume IDs match — always join by polymorphic keys

### 6.3 Event Lag
- Furbooks billing may lag SMS state changes (Kafka processing time)
- During reconciliation, allow for timing differences

### 6.4 Customer Identifier
- Phone number format may vary
- Normalize before cross-system joins

### 6.5 Vertical Partitioning
- Always filter by `vertical` (FURNITURE/APPLIANCE) in both systems
- Mixing verticals causes incorrect results

### 6.6 GST Rules
- Use CGST + SGST (intra-state) **OR** IGST (inter-state)
- **Never sum all three** — only one applies

### 6.7 NPA Classification
- `currently_npa` is computed based on overdue months
- `manually_marked_as_npa` is admin override
- Check both in queries

### 6.8 Swap Tenure
- SwapOut products have truncated tenure
- Original dates in `original_tenure_*` fields
- SwapIn inherits remaining tenure

### 6.9 Bundled vs Standalone
- Items can be standalone OR part of a bundle
- Check `bundle_id IS NULL` for standalone
- Bundled items may have different handling

### 6.10 State Machine Constraints
- State transitions are strictly defined per entity
- Invalid transitions are rejected at handler level
- Check `allowedStateTransitions` in event definitions

---

*Last updated: 2026-03-30*
