# Furlenco Tables Reference

## System Overview

```
SMS (order_management_systems_evolve)          Furbooks (furbooks_evolve)
orders ──┐                                     invoiceable_groups
items    ├── Kafka ──>                            ├── revenue_recognition_schedules → revenue_recognitions
plans    │                                        ├── invoice_schedules → invoice_cycles → invoices
returns  │                                        └── outstandings → outstanding_settlements → credit_notes
swaps    │
renewals ┘
```

**Key insight:** SMS drives lifecycle; Furbooks drives billing. They are linked via `accountable_entity_id + type` and `customer_identifier`. Furbooks lags SMS by hours — don't join expecting real-time parity.

---

## Furbooks Tables (furbooks_evolve)

### `invoiceable_groups`
**Row grain:** One row per order (subscription group)
**What it is:** Groups ALL billing for one order. One customer can have MANY groups.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — `invoiceable_group_id` in all other Furbooks tables |
| customer_identifier | VARCHAR | Unique per customer across systems |
| customer_name / email / contact | VARCHAR | Customer PII |
| customer_gstin | VARCHAR | For B2B tax |
| user_id | UUID | Gatekeeper user ID |
| city_id | INT | See city ID map below |

**Gotcha:** `invoiceable_group_id` ≠ `customer_identifier`. One customer → many groups (one per order). Never aggregate by `invoiceable_group_id` to get per-customer numbers.

---

### `revenue_recognitions`
**Row grain:** One row per entity per month (one billing period for one item/VAS/plan)
**What it is:** The core revenue record. Each row = one month of recognized/future revenue for one rental entity.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| revenue_recognition_schedule_id | UUID | Parent schedule |
| accountable_entity_id / type | UUID + VARCHAR | The entity being billed (ITEM, ATTACHMENT, VALUE_ADDED_SERVICE, PLAN, PENALTY) |
| invoiceable_group_id | UUID | FK to invoiceable_groups |
| city_id | INT | |
| start_date / end_date | DATE | Period this recognition covers |
| to_be_recognised_on | DATE | **Use this for month bucketing** |
| recognised_at | TIMESTAMP | When actually recognized (UTC) |
| monetary_components | JSONB | `taxableAmount`, `postTaxAmount`, `tax.total` |
| state | VARCHAR | `FUTURE`, `PROCESSED`, `CANCELLED`, `INVALIDATED`, `ON_HOLD` |
| recognition_type | VARCHAR | `ACCRUAL` (on invoice) or `DEFERRAL` (on payment) |
| recognition_frequency | VARCHAR | `MONTHLY` or `ONESHOT` |
| vertical | VARCHAR | `FURLENCO_RENTAL`, `FURLENCO_SALE`, `UNLMTD` |
| deleted_at | TIMESTAMP | **ALWAYS filter `WHERE deleted_at IS NULL`** |
| is_migrated | BOOLEAN (VARCHAR) | Filter `= 'false'` for clean data |

**State filter for revenue:** `state IN ('PROCESSED', 'FUTURE') AND deleted_at IS NULL`
**MRR filter:** add `to_be_recognised_on >= DATE_TRUNC('month', ...) AND to_be_recognised_on < DATE_TRUNC('month', ...) + INTERVAL '1 month'`
**Monetary:** `json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT` — this is the **full tenure amount as a float**. For monthly figures, divide by months.
**ONESHOT recognition:** `recognition_frequency = 'ONESHOT'` rows represent a single lump payment (e.g., delivery fee), not recurring revenue. Exclude from MRR.

---

### `revenue_recognition_schedules`
**Row grain:** One row per entity per rental period (full tenure schedule)
**What it is:** Parent of revenue_recognitions. Represents the full billing arrangement for one rental period.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| accountable_entity_id / type | UUID + VARCHAR | |
| invoiceable_group_id | UUID | |
| start_date / end_date | DATE | Full period |
| recognition_type | VARCHAR | ACCRUAL / DEFERRAL |
| recognition_frequency | VARCHAR | MONTHLY / ONESHOT |
| monetary_components | JSONB | |
| state | VARCHAR | `PENDING`, `STARTED`, `COMPLETED`, `CANCELLED`, `INVALIDATED` |
| vertical | VARCHAR | |
| is_migrated | BOOLEAN (VARCHAR) | |

**Join:** `revenue_recognitions.revenue_recognition_schedule_id = revenue_recognition_schedules.id`

---

### `invoice_cycles`
**Row grain:** One row per entity per month (one billing cycle)
**What it is:** The billing counterpart to revenue_recognitions. Parallel structure — NOT the same as revenue_recognitions.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| invoice_schedule_id | UUID | Parent schedule |
| accountable_entity_id / type | UUID + VARCHAR | |
| invoiceable_group_id | UUID | |
| city_id | INT | |
| start_date / end_date | DATE | Billing period |
| to_be_invoiced_on | DATE | When to generate invoice |
| invoiced_at | TIMESTAMP | When invoiced (UTC) |
| invoice_id | UUID | FK to invoices |
| monetary_components | JSONB | |
| state | VARCHAR | `AWAITING_RECOGNITION`, `READY_TO_BE_INVOICED`, `INVOICED`, `CANCELLED`, `INVALIDATED`, `ON_HOLD` |
| revenue_recognition_type | VARCHAR | ACCRUAL / DEFERRAL |
| vertical | VARCHAR | |
| deleted_at | TIMESTAMP | **ALWAYS filter `WHERE deleted_at IS NULL`** |

**State filter for billing:** `state IN ('INVOICED', 'READY_TO_BE_INVOICED') AND deleted_at IS NULL`
**Join to revenue_recognitions:** NOT via FK — use `ic.accountable_entity_id = rr.accountable_entity_id AND ic.accountable_entity_type = rr.accountable_entity_type AND ic.start_date = rr.start_date`
**Critical gotcha:** `invoice_cycles` ≠ `revenue_recognitions`. Do NOT substitute one for the other. They have parallel structures but serve different purposes (billing vs. revenue).

---

### `invoice_schedules`
**Row grain:** One row per entity per billing period
**Join:** `invoice_cycles.invoice_schedule_id = invoice_schedules.id`

---

### `invoices`
**Row grain:** One row per customer invoice (may cover multiple items)

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| serial_code | VARCHAR | Human-readable invoice number |
| customer_identifier | VARCHAR | |
| payment_status | VARCHAR | `PAID`, `UNPAID` |
| issue_date | DATE | |
| data | JSONB | Full invoice detail |
| is_downloadable | BOOLEAN (VARCHAR) | |
| vertical | VARCHAR | |

---

### `outstandings`
**Row grain:** One row per unpaid amount
**What it is:** Tracks money owed. Includes overdue renewals, MTP penalties.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| customer_identifier | VARCHAR | |
| accountable_entity_id / type | UUID + VARCHAR | |
| city_id | INT | |
| invoice_id / invoice_cycle_id | UUID | Linked billing records |
| monetary_components | JSONB | |
| total_amount | NUMERIC | **Use this directly — NOT the JSON extraction** |
| state | VARCHAR | `TO_BE_SETTLED`, `SETTLEMENT_IN_PROGRESS`, `SETTLED` |
| type | VARCHAR | `RENEWAL_OVERDUE`, `MIN_TENURE_PENALTY` |
| source | VARCHAR | |
| vertical | VARCHAR | |

**State filter:** `state = 'TO_BE_SETTLED'`
**Amount:** use `total_amount` (NUMERIC column) directly. Do NOT use `json_extract_path_text` for outstandings amounts.

---

### `outstanding_settlements`
**Row grain:** One settlement record per outstanding paid/waived

| Column | Type | Notes |
|---|---|---|
| outstanding_id | UUID | FK to outstandings |
| source | VARCHAR | `PAYMENT` or `WAIVER` |
| reason | VARCHAR | `PAYMENT_RECEIVED`, `COMPENSATION`, `BILLING_ERROR`, `MIGRATION_ERROR`, etc. |
| credit_note_id | UUID | Populated when source = WAIVER |
| payment_reference_id | UUID | Populated when source = PAYMENT |
| total_amount | NUMERIC | |

---

### `credit_notes`
**Row grain:** One credit note per refund/waiver event

| Column | Type | Notes |
|---|---|---|
| serial_code | VARCHAR | Human-readable CN number |
| invoice_id | UUID | Original invoice being credited |
| customer_identifier | VARCHAR | |
| data | JSONB | Full CN detail |
| is_migrated | BOOLEAN (VARCHAR) | |

---

### `refunds` / `refund_initiations`
**Row grain:** One refund per refund event

| Column | Type | Notes |
|---|---|---|
| state | VARCHAR | `INITIATED`, `PROCESSED`, `FAILED` |
| original_payment_id | UUID | |
| monetary_components | JSONB | |
| completed_at | TIMESTAMP (UTC) | |

---

## SMS Tables (order_management_systems_evolve)

### `items`
**Row grain:** One row per rental product per order
**What it is:** The core SMS lifecycle record. One item = one physical product in one subscription.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — this is `accountable_entity_id` in Furbooks when `accountable_entity_type = 'ITEM'` |
| name | VARCHAR | Item name |
| order_id | UUID | FK to orders |
| bundle_id | UUID | FK to bundles; NULL if not in a bundle |
| composite_item_id | UUID | FK to composite_items; NULL if not composite |
| plan_id | UUID | FK to plans; NULL for non-UNLMTD |
| user_id | UUID | Customer user ID |
| user_details | JSONB | `{ name, emailId, contactNo }` — NOT flat columns, always extract |
| vertical | VARCHAR | RENTAL, UNLMTD, etc. |
| state | VARCHAR | 25+ states (see below) |
| activation_date | DATE | Delivery date = subscription start |
| charged_till_date | DATE | Last date billing applies (CTD) |
| tenure_in_months | INT | Contract length |
| tenure_start_date / tenure_end_date | DATE | Billing period |
| pickup_date | DATE | Date item was picked up — flat column, no extra join |
| is_migrated_for_evolve | BOOLEAN | gringotts_evolve migration flag |
| is_autopay_enabled | BOOLEAN | Current autopay status |
| renewal_overdue_cycle_start_date | DATE | NPA tracking |
| months_since_renewal_overdue | INT | NPA: calculated months |
| currently_npa | BOOLEAN | Computed NPA flag |

**Active filter:** `state IN ('ACTIVE', 'RENEWAL_OVERDUE')`
**State machine:** `CREATED → AWAITING_STOCK → DELIVERY_SCHEDULED → DELIVERY_IN_TRANSIT → OUT_FOR_DELIVERY → DELIVERED → INSTALLED → ACTIVE`
Lifecycle: `RENEWAL_OVERDUE | SERVICE_ACTIVITY_IN_PROGRESS | REPLACEMENT_IN_PROGRESS | SWAP_IN_PROGRESS`
Pickup: `PICKUP_SCHEDULED → OUT_FOR_PICKUP → PICKED_UP`
Terminal: `CANCELLED | PURCHASED | SWAPPED`

**JSONB extraction:**
```sql
JSON_EXTRACT_PATH_TEXT(user_details, 'name')      -- user_name
JSON_EXTRACT_PATH_TEXT(user_details, 'emailId')   -- email_id
JSON_EXTRACT_PATH_TEXT(user_details, 'contactNo') -- contact
```
**Critical:** `user_name`, `email_id`, `contact` are NOT flat columns.

---

### `orders`
**Row grain:** One row per customer order

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| display_id | VARCHAR | Human-readable order ID (e.g. "ORD123") |
| user_id | UUID | Customer user ID |
| user_details | JSONB | `{ id, displayId, name, emailId, contactNo }` |
| state | VARCHAR | `AWAITING_PAYMENT → AWAITING_KYC_APPROVAL → TO_BE_FULFILLED → FULFILLMENT_IN_PROGRESS → FULFILLED \| CANCELLED` |
| autopay_details | JSONB | `{ eligible (bool), maxMandateAmount }` — autopay eligibility at order time |
| segments_snapshot | JSONB | `{ segments: ["RENTAL_CUSTOMER", ...] }` |
| payment_details | JSONB | |
| created_at | TIMESTAMP UTC | = order_date (when placed, NOT activation date) |

**Customer identifier:** `JSON_EXTRACT_PATH_TEXT(user_details, 'displayId')`

---

### `plans`
**Row grain:** One row per UNLMTD subscription plan
**What it is:** Used when `entity_type = 'PLAN'`. UNLMTD-only.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | |
| display_id | VARCHAR | e.g. "PLN123" |
| state | VARCHAR | ACTIVATED, RENEWAL_OVERDUE, etc. |
| charged_till_date | DATE | Same semantics as `items.charged_till_date` |
| activation_date | DATE | Subscription start |
| tenure_in_months | INT | |

---

### `bundles`
**Row grain:** One row per bundle (group of items sold together)

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — referenced by `items.bundle_id`; used when `renewals.entity_type = 'BUNDLE'` |
| name | VARCHAR | Bundle name |
| order_id | UUID | FK to orders |
| bundle_id | UUID | NULL for top-level bundles (self-referential) |

---

### `composite_items`
**Row grain:** One row per composite grouping
**What it is:** Used when `entity_type = 'COMPOSITE_ITEM'`.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — referenced by `items.composite_item_id` |
| name | VARCHAR | |
| order_id | UUID | FK to orders |
| bundle_id | UUID | FK to bundles |
| plan_id | UUID | FK to plans |
| user_id | UUID | |

---

### `attachments`
**Row grain:** One row per attachment entity
**What it is:** Accessory bundled with an item. Used when `entity_type = 'ATTACHMENT'`. Schema mirrors `items`.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| name | VARCHAR | |
| order_id | UUID | FK to orders |
| bundle_id | UUID | FK to bundles |
| user_id | UUID | |
| user_details | JSONB | Same structure as `items.user_details` |
| state | VARCHAR | |

---

### `Value_Added_Services`
**Row grain:** One row per VAS attached to a subscription entity or renewal
**What it is:** Add-on services — delivery, installation, etc. Becomes `accountable_entity_type = 'VALUE_ADDED_SERVICE'` in Furbooks.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| state | VARCHAR | **Always filter `state <> 'CANCELLED'`** |
| entity_id | UUID | Polymorphic FK to parent entity |
| entity_type | ENUM | ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN |
| user_action_id | UUID | = `renewal_transactions.id` when `user_action_type = 'RENEWAL_TRANSACTION'` |
| user_action_type | VARCHAR | RENEWAL_TRANSACTION, etc. |
| name | VARCHAR | VAS name |
| payment_details | JSONB | Source for VAS amount |
| start_date / end_date | DATE | Used for per-month VAS calculation |
| created_at | TIMESTAMP UTC | |

**Amount extraction:**
```sql
JSON_EXTRACT_PATH_TEXT(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')
```
**Per-month amount (derived):** `amount / NULLIF(DATEDIFF(day, start_date, end_date) / 30.4, 0)`

---

### `renewal_transactions`
**Row grain:** One row per payment-to-renewal bridge event
**What it is:** The spine connecting `gringotts_evolve.Payments` to renewals.

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — referenced by `renewals.renewal_transaction_id` and `Value_Added_Services.user_action_id` |
| payment_id | UUID | FK to `gringotts_evolve.Payments.id` |
| user_id | UUID | Customer user ID |
| vertical | VARCHAR | RENTAL, UNLMTD, etc. |
| state | VARCHAR | PAID, FAILED, etc. |
| created_at | TIMESTAMP UTC | |

**Critical:** NEVER join `Payments` directly to `renewals`. Always go through `renewal_transactions`.

---

### `renewals`
**Row grain:** One row per renewed entity per renewal transaction

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK — referenced by `furbooks_evolve.revenue_recognitions.external_reference_id` |
| renewal_transaction_id | UUID | FK to renewal_transactions |
| entity_type | ENUM | ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN |
| entity_id | UUID | Polymorphic FK to entity identified by `entity_type` |
| type | VARCHAR | Renewal type (FUTURE / IMMEDIATE) |
| applicable_on | DATE | When renewal takes effect |
| applied_on | DATE | When actually applied |
| state | VARCHAR | INITIATED, AWAITING_PAYMENT, APPLIED, CANCELLED |
| tenure_in_months | INT | New tenure after renewal |
| payment_details | JSONB | |
| created_at | TIMESTAMP UTC | |

---

### `returns`
**Row grain:** One row per return request

| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| display_id | VARCHAR | e.g. "RET123" |
| state | VARCHAR | `INITIATED → AWAITING_PICKUP → COMPLETED \| CANCELLED` |
| user_details | JSONB | `{ name, emailId, contactNo }` |
| plan_id | UUID | FK to plans (set when return is for a plan) |
| created_at | TIMESTAMP UTC | = return_request_date (use MIN per item for earliest return) |

**Churn:** `return.state = 'COMPLETED'` AND all items in `PICKED_UP` state.

---

### `return_items`
**Row grain:** Junction — one row per item within a return

| Column | Type | Notes |
|---|---|---|
| return_id | UUID | FK to returns |
| item_id | UUID | FK to items |
| state | VARCHAR | PENDING, COMPLETED |

**Deduplication required:** Can have multiple rows per item (cancellation + re-creation). Always deduplicate before joining.

---

### `return_attachments`
**Row grain:** Junction — returns ↔ attachments

| Column | Type | Notes |
|---|---|---|
| return_id | UUID | FK to returns |
| attachment_id | UUID | FK to attachments |
| state | VARCHAR | |

---

### `return_bundles`
**Row grain:** Junction — returns ↔ bundles

| Column | Type | Notes |
|---|---|---|
| return_id | UUID | FK to returns |
| bundle_id | UUID | FK to bundles |
| state | VARCHAR | |

---

### `return_composite_items`
**Row grain:** Junction — returns ↔ composite_items

| Column | Type | Notes |
|---|---|---|
| return_id | UUID | FK to returns |
| composite_item_id | UUID | FK to composite_items |
| state | VARCHAR | |

---

### `rent_to_purchase_items`
**Row grain:** One row per TTO (Take The Order / Transfer-to-Ownership) event

| Column | Type | Notes |
|---|---|---|
| item_id | UUID | FK to items |
| payment_details | JSONB | Source for TTO amount |

**Amount extraction:** `JSON_EXTRACT_PATH_TEXT(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')`

---

### `state_transitions`
**Row grain:** One row per lifecycle state change on any entity

| Column | Type | Notes |
|---|---|---|
| entity_id | UUID | FK to entity being transitioned |
| entity_type | VARCHAR | e.g. 'ITEM' |
| to_state | VARCHAR | Target state (e.g. 'ACTIVE', 'DELIVERED') |
| created_at | TIMESTAMP UTC | When transition occurred |
| snapshot | JSONB | Contains `{ tenureInMonths: ... }` at time of transition |

**Common use — derive original tenure at activation:**
```sql
SELECT entity_id AS item_id,
       JSON_EXTRACT_PATH_TEXT(snapshot::VARCHAR, 'tenureInMonths') AS order_plan
FROM state_transitions
WHERE entity_type = 'ITEM'
  AND to_state IN ('ACTIVE', 'DELIVERED')
QUALIFY ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY created_at ASC) = 1
```

---

### `swap_items`
**Row grain:** Junction — tracks which items are swapped in/out

| Column | Type | Notes |
|---|---|---|
| item_id | UUID | FK to items |
| action | ENUM | `SWAP_IN` or `SWAP_OUT` |

---

## Tables That Do NOT Exist in SMS

These are common mistakes — do not query them:

| Wrong reference | Correct replacement |
|---|---|
| `sms.users` | JSONB `items.user_details` |
| `sms.subscriptions` | `items.charged_till_date`, `items.is_migrated_for_evolve` |
| `sms.billing_cycles` | Does not exist |
| `sms.pickups` | Use `items.pickup_date` (flat column) |
| `sms.return_requests` | Correct table: `returns` |
| `sms.user_segments` | JSONB `orders.segments_snapshot` |
| `rented_products` | Does not exist |
| `autopay_mandates` | Lives in `gringotts_evolve`, not SMS |

---

## Join Keys Cheat Sheet

| From | To | Join |
|---|---|---|
| revenue_recognitions | revenue_recognition_schedules | `rr.revenue_recognition_schedule_id = rrs.id` |
| invoice_cycles | invoice_schedules | `ic.invoice_schedule_id = is.id` |
| invoice_cycles ↔ revenue_recognitions | (parallel, no FK) | `ic.accountable_entity_id = rr.accountable_entity_id AND ic.accountable_entity_type = rr.accountable_entity_type AND ic.start_date = rr.start_date` |
| outstandings | invoice_cycles | `o.invoice_cycle_id = ic.id` |
| outstandings | invoices | `o.invoice_id = inv.id` |
| outstanding_settlements | outstandings | `os.outstanding_id = o.id` |
| outstanding_settlements | credit_notes | `os.credit_note_id = cn.id` (WAIVER only) |
| All Furbooks | invoiceable_groups | `invoiceable_group_id` |
| Furbooks ↔ SMS | (cross-system) | `accountable_entity_id + accountable_entity_type` |
| Furbooks ↔ SMS actions | (cross-system) | `external_reference_id + external_reference_type` |
| SMS orders | customer_identifier | `JSON_EXTRACT_PATH_TEXT(user_details, 'displayId')` |
| renewal_transactions | renewals | `rt.id = r.renewal_transaction_id` |
| gringotts Payments | renewal_transactions | `p.id = rt.payment_id` (NEVER join Payments directly to renewals) |
| renewals / VAS | items | `r.entity_id = i.id AND r.entity_type = 'ITEM'` (polymorphic) |
| renewals / VAS | bundles | `r.entity_id = b.id AND r.entity_type = 'BUNDLE'` |
| Value_Added_Services | renewal_transactions | `vas.user_action_id = rt.id AND vas.user_action_type = 'RENEWAL_TRANSACTION'` |
| return_items | returns + items | `ri.return_id = ret.id AND ri.item_id = i.id` |
| state_transitions | items | `st.entity_id = i.id AND st.entity_type = 'ITEM'` |

---

## monetary_components JSON Structure (All Furbooks Tables)

```json
{
  "taxableAmount": 10000.00,
  "tax": {
    "total": 1800.00,
    "breakup": {
      "cgst": { "rate": 0.09, "amount": 900.00 },
      "sgst": { "rate": 0.09, "amount": 900.00 },
      "igst": { "rate": 0.00, "amount": 0.00 }
    }
  },
  "postTaxAmount": 11800.00,
  "discounts": [{ "code": "SUMMER2024", "amount": 500.00 }]
}
```

**Extraction:** `json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT`
**Tax:** CGST+SGST (intra-state) OR IGST (inter-state). NEVER sum all three.
**outstandings exception:** use `total_amount` NUMERIC column directly, not JSON.

---

## SMS pricing_details JSON Structure

```json
{
  "basePrice": "1000.00",
  "taxAmount": "180.00",
  "postTaxPrice": "1180.00",
  "taxDetails": { "igstPercentage": "0.00", "cgstPercentage": "9.00", "sgstPercentage": "9.00" }
}
```

**Critical:** SMS stores monetary values as **STRING**. Always `CAST(... AS DOUBLE)`.
**Tax rate format:** SMS = percentages (9.00 = 9%). Furbooks = decimals (0.09 = 9%). Never compare directly.

---

## Entity Type Reference

| accountable_entity_type | What it is |
|---|---|
| `ITEM` | A physical rental product (furniture, appliance) |
| `ATTACHMENT` | Accessory bundled with an item |
| `VALUE_ADDED_SERVICE` | Delivery, installation, service charges |
| `PLAN` | UNLMTD subscription plan |
| `PENALTY` | MTP or overdue penalty |

---

## City IDs

1=Bengaluru, 2=Mumbai, 3=Pune, 4=Delhi, 5=Gurugram, 6=Noida, 7=Hyderabad, 8=Chennai, 9=Goa, 10=Ghaziabad, 11=Faridabad, 12=Jaipur, 13=Mysuru, 14=Ahmedabad, 15=Kolkata, 16=Chandigarh, 17=Nashik, 18=Vijayawada, 19=Patiala, 20=Meerut, 21=Panipat, 22=Ambala, 23=Sonipat, 24=Karnal, 25=Hosur, 26=Coimbatore, 27=Gandhinagar, 28=Lucknow, 29=Indore

No dimension table — use a CASE expression or VALUES CTE.

---

## Glossary

| Term | Meaning |
|---|---|
| MRR | Monthly Recurring Revenue |
| MTP | Minimum Tenure Policy — penalty for returning before minimum period |
| VAS | Value Added Services (delivery, installation) |
| NPA | Non-Performing Asset — customer with overdue payment |
| Churn | Full pickup — all items returned and picked up |
| Partial Pickup | Some items picked up, customer still active |
| SMS / OMS | Subscription Management System (lifecycle) |
| Furbooks | Accounting/billing system |
| Gringotts | Payment gateway |
| Gatekeeper | User authentication service |
| ACCRUAL | Revenue recognized on invoice date |
| DEFERRAL | Revenue recognized on payment receipt |
| Swap | Exchange one product for another — cancels old billing, starts new |
| ONESHOT | Single non-recurring recognition (e.g. delivery fee) |
