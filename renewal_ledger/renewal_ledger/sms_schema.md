# SMS Service — Table Schema Reference

**Database:** `order_management_systems_evolve`
**Last updated:** 2026-03-09
**Purpose:** Reference for all SMS table schemas and relationships used in the `renewal_ledger` ETL pipeline.

---

## Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Confirmed — used in ETL or explicitly confirmed in CLAUDE.md / source_mapping.md |
| ⚠️ | Preliminary — column/path needs schema validation before first run |
| ❓ | Blocked — pending Akshay confirmation |

---

## Tables

### 1. `renewal_transactions` ✅
Payment-to-renewal bridge. The spine entry point from `gringotts_evolve.Payments`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | Referenced by `renewals.renewal_transaction_id` and `Value_Added_Services.user_action_id` |
| `payment_id` | FK | → `gringotts_evolve.Payments.id` |
| `user_id` | — | Customer user ID |
| `vertical` | — | RENTAL, UNLMTD, etc. = `vertical` in ledger |
| `state` | — | PAID, FAILED, etc. |
| `created_at` | UTC timestamp | — |

---

### 2. `renewals` ✅
Renewal event spine. One row per renewed entity per renewal transaction.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | Referenced by `furbooks_evolve.revenue_recognitions.external_reference_id` |
| `renewal_transaction_id` | FK | → `renewal_transactions.id` |
| `entity_type` | ENUM | ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN |
| `entity_id` | — | Polymorphic FK → entity identified by `entity_type` |
| `type` | — | = `transaction_type_detail` in ledger (renewal type alias) |
| `applicable_on` | DATE | When renewal takes effect |
| `applied_on` | DATE | When actually applied |
| `state` | — | INITIATED, AWAITING_PAYMENT, APPLIED, CANCELLED |
| `cancellable_until` | — | Window until which a renewal can be cancelled ⚠️ confirm column name |
| `payment_details` | JSONB | — |
| `tenure_in_months` | INT | New tenure after renewal |
| `created_at` | UTC timestamp | — |

---

### 3. `items` ✅
Core subscription entity. Primary source for user details, lifecycle dates, and item state.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | — |
| `name` | VARCHAR | Item name; used in `COALESCE(it.name, it_entity.name)` for entity_name |
| `order_id` | FK | → `orders.id` |
| `bundle_id` | FK | → `bundles.id`; NULL if not in a bundle |
| `composite_item_id` | FK | → `composite_items.id`; NULL if not composite |
| `plan_id` | FK | → `plans.id`; NULL for non-UNLMTD items |
| `user_id` | — | Customer user ID |
| `user_details` | JSONB | `{ name, emailId, contactNo }` — source for user_name, email_id, contact |
| `vertical` | — | RENTAL, UNLMTD, etc. |
| `state` | — | ACTIVE, RENEWAL_OVERDUE, PICKED_UP, CANCELLED, etc. |
| `activation_date` | DATE | Delivery date = subscription start = `activation_date` in ledger |
| `charged_till_date` | DATE | = `charge_till_date` in ledger; CTD |
| `tenure_in_months` | INT | Contract length |
| `tenure_start_date` | DATE | Billing period start |
| `tenure_end_date` | DATE | Billing period end |
| `pickup_date` | DATE | Date item was picked up (exit event); flat column — no extra join needed |
| `is_migrated_for_evolve` | BOOLEAN | gringotts_evolve migration flag |
| `is_autopay_enabled` | BOOLEAN | Current autopay status on item |
| `renewal_overdue_cycle_start_date` | DATE | NPA tracking |
| `months_since_renewal_overdue` | INT | NPA: calculated months |
| `currently_npa` | BOOLEAN | Computed NPA flag |

**JSONB extraction (Redshift):**
```sql
JSON_EXTRACT_PATH_TEXT(user_details, 'name')       -- user_name
JSON_EXTRACT_PATH_TEXT(user_details, 'emailId')    -- email_id
JSON_EXTRACT_PATH_TEXT(user_details, 'contactNo')  -- contact
```

> **CRITICAL:** `user_name`, `email_id`, `contact` are NOT flat columns — they are inside the `user_details` JSONB blob. Never query them as `items.user_name`.

---

### 4. `orders` ✅
Order header. Acquisition context and customer segmentation.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | — |
| `user_id` | — | Customer user ID |
| `display_id` | VARCHAR | Human-readable order ID (e.g., "ORD123") |
| `state` | — | TO_BE_FULFILLED, FULFILLED, CANCELLED, etc. |
| `created_at` | UTC timestamp | = `order_date` in ledger (when order was placed — NOT activation date) |
| `autopay_details` | JSONB | `{ eligible (bool), maxMandateAmount }` — autopay eligibility at order time |
| `segments_snapshot` | JSONB | `{ segments: ["RENTAL_CUSTOMER", "ACTIVE_RENTAL_CUSTOMER", ...] }` |
| `payment_details` | JSONB | — |
| `coupon_code` | VARCHAR | = `order_coupon` in ledger ⚠️ verify column exists |
| `user_details` | JSONB | `{ id, displayId, name, emailId, contactNo }` |

**JSONB extraction (Redshift):**
```sql
JSON_EXTRACT_PATH_TEXT(autopay_details, 'eligible')           -- autopay eligible at order time
JSON_EXTRACT_PATH_TEXT(segments_snapshot, 'segments', '0')    -- acquisition_segment ⚠️ verify path
```

---

### 5. `plans` ✅
UNLMTD subscription plan container. Used when `entity_type = 'PLAN'`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | — |
| `user_id` | — | Customer user ID |
| `display_id` | VARCHAR | e.g., "PLN123" |
| `state` | — | ACTIVATED, RENEWAL_OVERDUE, etc. |
| `charged_till_date` | DATE | Same semantics as `items.charged_till_date` |
| `activation_date` | DATE | Subscription start |
| `tenure_in_months` | INT | — |

---

### 6. `attachments` ⚠️
Attachment entity. Schema inferred from `entity_type` usage and `return_attachments` junction table.

> **Note:** No explicit CREATE TABLE found. Schema mirrors `items` in structure. Used when `renewals.entity_type = 'ATTACHMENT'`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | ⚠️ inferred |
| `name` | VARCHAR | ⚠️ inferred |
| `order_id` | FK | → `orders.id` ⚠️ inferred |
| `bundle_id` | FK | → `bundles.id` ⚠️ inferred |
| `user_id` | — | ⚠️ inferred |
| `user_details` | JSONB | ⚠️ inferred — likely same structure as `items.user_details` |
| `state` | — | ⚠️ inferred |

---

### 7. `bundles` ✅
Bundle container grouping multiple items.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | Referenced by `items.bundle_id`; used when `renewals.entity_type = 'BUNDLE'` |
| `name` | VARCHAR | Bundle name |
| `order_id` | FK | → `orders.id` |
| `bundle_id` | FK (self-ref) | NULL for top-level bundles |

---

### 8. `composite_items` ✅
Composite grouping. Used when `entity_type = 'COMPOSITE_ITEM'`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | Referenced by `items.composite_item_id` |
| `name` | VARCHAR | — |
| `order_id` | FK | → `orders.id` |
| `bundle_id` | FK | → `bundles.id` |
| `plan_id` | FK | → `plans.id` |
| `user_id` | — | Customer user ID |

---

### 9. `Value_Added_Services` ✅
Add-on services (VAS) attached to a subscription entity or renewal transaction.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | — |
| `state` | — | Filter: `state <> 'CANCELLED'` |
| `entity_id` | — | Polymorphic FK — ID of the parent entity |
| `entity_type` | ENUM | ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN |
| `user_action_id` | FK | = `renewal_transactions.id` when `user_action_type = 'RENEWAL_TRANSACTION'` |
| `user_action_type` | — | RENEWAL_TRANSACTION, etc. |
| `payment_details` | JSONB | Source for VAS amount |
| `name` | VARCHAR | VAS name — = `vas1` / `vas2` in ledger ✅ |
| `start_date` | DATE | Used for per_month_vas derived calculation |
| `end_date` | DATE | Used for per_month_vas derived calculation |
| `vas_name` | VARCHAR | ⚠️ alternative column name to verify |
| `per_month_amount` | NUMERIC | ⚠️ column name to verify |
| `created_at` | UTC timestamp | — |

**JSONB extraction:**
```sql
JSON_EXTRACT_PATH_TEXT(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')  -- VAS amount
```

**VAS amount per month (derived):**
```sql
amount / NULLIF(DATEDIFF(day, start_date, end_date) / 30.4, 0)
```

---

### 10. `returns` ✅
Return event header. One row per return request.

| Column | Type | Notes |
|--------|------|-------|
| `id` | PK | Referenced by `return_items.return_id` etc. |
| `state` | — | INITIATED, AWAITING_PICKUP, COMPLETED, CANCELLED |
| `created_at` | UTC timestamp | = `return_request_date` in ledger (use `MIN` per item for earliest return) |
| `display_id` | VARCHAR | e.g., "RET123" |
| `user_details` | JSONB | `{ name, emailId, contactNo }` |
| `plan_id` | FK | → `plans.id`; set when return is for a plan |

---

### 11. `return_items` ✅
Junction table: `returns` ↔ `items`. Actively used in ETL for `return_request_date` and `return_type`.

| Column | Type | Notes |
|--------|------|-------|
| `return_id` | FK | → `returns.id` |
| `item_id` | FK | → `items.id` |
| `state` | — | PENDING, COMPLETED ⚠️ verify exact enum values |

---

### 12. `return_attachments`
Junction table: `returns` ↔ `attachments`.

| Column | Type | Notes |
|--------|------|-------|
| `return_id` | FK | → `returns.id` |
| `attachment_id` | FK | → `attachments.id` |
| `state` | — | ⚠️ verify enum values |

---

### 13. `return_bundles`
Junction table: `returns` ↔ `bundles`.

| Column | Type | Notes |
|--------|------|-------|
| `return_id` | FK | → `returns.id` |
| `bundle_id` | FK | → `bundles.id` |
| `state` | — | ⚠️ verify enum values |

---

### 14. `return_composite_items`
Junction table: `returns` ↔ `composite_items`.

| Column | Type | Notes |
|--------|------|-------|
| `return_id` | FK | → `returns.id` |
| `composite_item_id` | FK | → `composite_items.id` |
| `state` | — | ⚠️ verify enum values |

---

### 15. `rent_to_purchase_items` ⚠️
TTO (Take The Order) events. Used when an item converts to ownership.

| Column | Type | Notes |
|--------|------|-------|
| `item_id` | FK | → `items.id` |
| `payment_details` | JSONB | Source for `tto_amount` |

**JSONB extraction:**
```sql
JSON_EXTRACT_PATH_TEXT(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')  -- tto_amount
```

> **NOTE:** `tto_coupon` column not confirmed in this table — use `NULL AS tto_coupon -- TODO: ask Akshay`.

---

### 16. `state_transitions` ⚠️
Lifecycle event log. Used to derive `order_plan` (tenure at acquisition).

| Column | Type | Notes |
|--------|------|-------|
| `entity_id` | — | FK to entity being transitioned |
| `entity_type` | — | e.g., 'ITEM' |
| `to_state` | — | Target state (e.g., 'ACTIVE', 'DELIVERED') |
| `created_at` | UTC timestamp | When transition occurred |
| `snapshot` | JSONB | Contains `{ tenureInMonths: ... }` ⚠️ path to verify |

**Usage pattern (order_plan CTE):**
```sql
SELECT entity_id AS item_id,
       CONCAT(JSON_EXTRACT_PATH_TEXT("snapshot"::VARCHAR, 'tenureInMonths', true), 'M') AS order_plan
FROM state_transitions
WHERE entity_type = 'ITEM'
  AND to_state IN ('ACTIVE', 'DELIVERED')
QUALIFY ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY created_at ASC) = 1
```

> ⚠️ Full table schema not confirmed — verify with Akshay before first production run.

---

### 17. `swap_items` ⚠️
Swap junction table. Used to classify item `order_type` as 'Swap In' or 'Swap Out'.

| Column | Type | Notes |
|--------|------|-------|
| `item_id` | FK | → `items.id` |
| `action` | ENUM | ⚠️ assumed values: 'SWAP_IN' / 'SWAP_OUT' — verify |

> ⚠️ Table name and column structure not confirmed. Assumed from usage pattern in `order_type_cte`.

---

### 18. Plan Cancellation — No Separate Table
> **There is no dedicated plan cancellation table in SMS.**

Cancellation is tracked via `state` columns on existing tables:

| Where | Column | Value |
|-------|--------|-------|
| `renewals` | `state` | `'CANCELLED'` |
| `renewals` | `cancellable_until` | Window for cancellation ⚠️ |
| `items` | `state` | `'CANCELLED'` |
| `Value_Added_Services` | `state` | `'CANCELLED'` (excluded by filter) |
| `plans` | `state` | Cancellation reflected in state value |

---

## Relationships

### Core Payment → Renewal Spine
```
gringotts_evolve.Payments.id
  └─→ renewal_transactions.payment_id
        └─→ renewals.renewal_transaction_id
```
> **NEVER** join `Payments` directly to `renewals`. Always go through `renewal_transactions`.

### Item Hierarchy
```
orders
  └─→ items.order_id
        ├─→ bundles.order_id         (when entity_type = 'BUNDLE')
        ├─→ composite_items.order_id (when entity_type = 'COMPOSITE_ITEM')
        ├─→ plans.id (via items.plan_id)
        └─→ attachments.order_id    (when entity_type = 'ATTACHMENT')
```

### Polymorphic Pattern
Both `renewals` and `Value_Added_Services` use polymorphic FK:
- `entity_type` — identifies the target table (ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN)
- `entity_id` — FK value into the identified table

```sql
-- Example: resolve entity_type = 'ITEM'
LEFT JOIN items it_entity ON it_entity.id = r.entity_id AND r.entity_type = 'ITEM'

-- Example: resolve entity_type = 'BUNDLE'
LEFT JOIN items it ON it.bundle_id = r.entity_id AND r.entity_type = 'BUNDLE'
```

### VAS Link to Renewal
```
renewal_transactions.id
  └─→ Value_Added_Services.user_action_id
        (where user_action_type = 'RENEWAL_TRANSACTION')
```

### Return Junction
```
returns.id
  └─→ return_items.return_id      → items.id via return_items.item_id
  └─→ return_attachments.return_id → attachments.id
  └─→ return_bundles.return_id     → bundles.id
  └─→ return_composite_items.return_id → composite_items.id
```

### TTO (Rent-to-Purchase)
```
items.id
  └─→ rent_to_purchase_items.item_id
```

### State Transitions (order_plan derivation)
```
items.id
  └─→ state_transitions.entity_id (where entity_type = 'ITEM')
        → first ACTIVE/DELIVERED transition → snapshot.tenureInMonths
```

---

## `entity_type` Enum Values

Used in `renewals.entity_type` and `Value_Added_Services.entity_type`:

| Value | Target Table |
|-------|-------------|
| `ITEM` | `items` |
| `ATTACHMENT` | `attachments` |
| `BUNDLE` | `bundles` |
| `COMPOSITE_ITEM` | `composite_items` |
| `PLAN` | `plans` |

---

## Items in SMS That Do NOT Exist

These were referenced in older code and have been corrected:

| Old Reference | Correct Replacement |
|---|---|
| `sms.users` (flat users table) | JSONB `items.user_details` |
| `sms.subscriptions` | `items.charged_till_date`, `items.is_migrated_for_evolve` |
| `sms.billing_cycles` | Does not exist |
| `sms.billing_line_items` | Does not exist |
| `sms.discount_configs` | Does not exist |
| `sms.renewal_pricing` | Does not exist |
| `sms.autopay_mandates` | Moved to `gringotts_evolve.autopay_mandates` |
| `sms.return_requests` | Correct table: `returns` |
| `sms.pickups` | Does not exist — use `items.pickup_date` (flat column) |
| `sms.user_segments` | JSONB `orders.segments_snapshot` |

---

## Open Items — Verify Before Production

| Item | Table | Question |
|------|-------|---------|
| `coupon_code` column | `orders` | ⚠️ Verify column exists |
| `cancellable_until` column | `renewals` | ⚠️ Verify column name |
| `state_transitions` schema | `state_transitions` | ⚠️ Verify all columns and `snapshot` JSONB path |
| `swap_items.action` enum | `swap_items` | ⚠️ Confirm 'SWAP_IN' / 'SWAP_OUT' values |
| `return_items.state` values | `return_items` | ⚠️ Confirm 'PENDING' / 'COMPLETED' are valid |
| `attachments` table schema | `attachments` | ⚠️ No CREATE TABLE found — verify columns |
| `vas_name` vs `name` | `Value_Added_Services` | ⚠️ ETL uses `name` — confirm this is the VAS label column |
| `per_month_amount` | `Value_Added_Services` | ⚠️ ETL derives this; confirm if flat column also exists |
| `tto_coupon` | `rent_to_purchase_items` | ❓ Column not confirmed — ask Akshay |
| `segments_snapshot` JSON path | `orders` | ⚠️ Confirm `{ segments: [...] }` structure and that index 0 = acquisition segment |
