# Furlenco Data Dictionary

> Auto-generated from JPA entities and Flyway migrations. Last updated: 2026-03-30.

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [SMS — Subscription Management System](#sms--subscription-management-system)
  - [orders](#orders)
  - [plans](#plans)
  - [bundles](#bundles)
  - [items](#items)
  - [attachments](#attachments)
  - [returns](#returns)
  - [return_items](#return_items)
  - [swaps](#swaps)
  - [settlements](#settlements)
  - [renewals](#renewals)
  - [renewal_transactions](#renewal_transactions)
  - [penalty](#penalty)
  - [penalty_waivers](#penalty_waivers)
  - [npa_markings](#npa_markings)
  - [disputes](#disputes)
  - [disputed_products](#disputed_products)
  - [service_requests](#service_requests)
  - [replacements](#replacements)
  - [cart_checkouts](#cart_checkouts)
  - [tenure_adjustments](#tenure_adjustments)
  - [unlmtd_swaps](#unlmtd_swaps)
  - [product_concerns](#product_concerns)
  - [value_added_services](#value_added_services)
  - [events (SMS)](#events-sms)
  - [side_effects](#side_effects)
- [Furbooks — Double-Entry Bookkeeping](#furbooks--double-entry-bookkeeping)
  - [invoiceable_groups](#invoiceable_groups)
  - [invoiceable_entity_genograms](#invoiceable_entity_genograms)
  - [address_snapshots](#address_snapshots)
  - [invoice_schedules](#invoice_schedules)
  - [invoice_cycles](#invoice_cycles)
  - [provisional_invoice_cycles](#provisional_invoice_cycles)
  - [provisional_invoice_cycle_waivers](#provisional_invoice_cycle_waivers)
  - [revenue_recognition_schedules](#revenue_recognition_schedules)
  - [revenue_recognitions](#revenue_recognitions)
  - [invoices](#invoices)
  - [credit_notes](#credit_notes)
  - [payment_receipts](#payment_receipts)
  - [refund_vouchers](#refund_vouchers)
  - [refunds](#refunds)
  - [refund_initiations](#refund_initiations)
  - [outstandings](#outstandings)
  - [outstanding_settlements](#outstanding_settlements)
  - [outstanding_waiver_limits_config](#outstanding_waiver_limits_config)
  - [ledgers](#ledgers)
  - [accounts](#accounts)
  - [journals](#journals)
  - [journal_entries](#journal_entries)
  - [journal_entry_transaction_groups](#journal_entry_transaction_groups)
  - [journal_entry_transactions](#journal_entry_transactions)
  - [events (Furbooks)](#events-furbooks)
  - [enrichments](#enrichments)
  - [notifications](#notifications)
  - [gst_migrations](#gst_migrations)
  - [sequence_generators](#sequence_generators)
- [Entity Relationship Diagram](#entity-relationship-diagram)
- [Cross-System Relationships](#cross-system-relationships)
- [Key Enums Reference](#key-enums-reference)

---

## Architecture Overview

```
┌──────────────────────────────┐        Kafka        ┌──────────────────────────────┐
│  SMS (Subscription Mgmt)     │ ──── events ──────▶ │  Furbooks (Billing/Ledger)   │
│  DB: order_management_       │                      │  DB: furbooks_evolve         │
│      systems_evolve          │                      │                              │
│  Read Replica:               │                      │  Double-entry bookkeeping    │
│  order_management_           │                      │  Revenue recognition         │
│      systems_evolve_reads    │                      │  Invoicing & outstandings    │
└──────────────────────────────┘                      └──────────────────────────────┘
```

**Tech Stack:** Java 17, Spring Boot, Flyway migrations, PostgreSQL (Redshift for analytics), JSONB for monetary components.

---

## SMS — Subscription Management System

### orders

The root user action — a customer placing a new furniture/appliance subscription order.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | Human-readable order ID |
| `channel` | VARCHAR | YES | ENUM: OrderChannel | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | FURNITURE or APPLIANCE |
| `state` | VARCHAR | NO | ENUM: OrderState | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `cart_id` | BIGINT | NO | | External cart reference |
| `cart_checkout_id` | BIGINT | YES | FK → cart_checkouts | |
| `plan_id` | BIGINT | YES | FK → plans | |
| `user_id` | BIGINT | NO | | External user ID |
| `placed_by` | VARCHAR | NO | | Agent/system who placed |
| `user_details` | JSONB | YES | | Customer name, email, phone, identifier |
| `payment_details` | JSONB | NO | | Payment gateway info |
| `offers_snapshot` | JSONB | NO | | Applied offers at time of order |
| `serviceability_master` | JSONB | NO | | City/logistics config snapshot |
| `logistics_attributes_snapshot` | JSONB | NO | | Delivery capacity info |
| `autopay_details` | JSONB | YES | | Auto-debit mandate info |
| `segments_snapshot` | JSONB | YES | | User segmentation data |
| `device_parameters` | JSONB | YES | | Device info at checkout |
| `snapshotted_delivery_address_id` | BIGINT | YES | FK → snapshotted_addresses | |
| `snapshotted_billing_address_id` | BIGINT | YES | FK → snapshotted_addresses | |
| `is_migrated_for_evolve` | BOOLEAN | YES | Default: false | Legacy migration flag |
| `migration_details` | JSONB | YES | | |
| `is_upsell` | BOOLEAN | YES | Default: false | |
| `is_sfd_selected` | BOOLEAN | NO | Default: false | Specific fulfillment date |
| `is_opted_for_early_fulfillment` | BOOLEAN | NO | Default: false | |
| `sfd_captured_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `orders` → `plans` (many-to-one via `plan_id`)
- `orders` → `cart_checkouts` (many-to-one via `cart_checkout_id`)
- `orders` ← `bundles` (one-to-many, `bundles.order_id`)
- `orders` ← `items` (one-to-many, `items.order_id`)
- `orders` ← `attachments` (one-to-many, `attachments.order_id`)

---

### plans

A subscription plan — the top-level product grouping that defines tenure and pricing.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | Human-readable plan ID |
| `name` | VARCHAR | NO | | Plan name |
| `state` | VARCHAR | NO | ENUM: PlanState | |
| `user_id` | BIGINT | NO | | |
| `delivery_address_id` | BIGINT | NO | | External address ref |
| `tenure_in_months` | INTEGER | NO | | Subscription duration |
| `tenure_start_date` | DATE | YES | | |
| `tenure_end_date` | DATE | YES | | |
| `activation_date` | DATE | YES | | When plan became ACTIVE |
| `charged_till_date` | DATE | YES | | Billing watermark |
| `catalog_plan_snapshot` | JSONB | NO | | Catalog config at checkout |
| `pricing_details` | JSONB | YES | | Original pricing |
| `current_pricing_details` | JSONB | YES | | Current (post-renewal) pricing |
| `payment_details` | JSONB | YES | | |
| `user_details` | JSONB | NO | | |
| `offers_snapshot` | JSONB | YES | | |
| `hsn_code` | VARCHAR | NO | | GST HSN code |
| `damage_waiver_policy` | JSONB | NO | | |
| `cancellation_refund_policy` | JSONB | NO | | |
| `min_tenure_penalty_policy` | JSONB | YES | | Early termination rules |
| `renewal_overdue_cycle_start_date` | DATE | YES | | When overdue period started |
| `renewal_overdue_cycle_end_date` | DATE | YES | | |
| `months_since_renewal_overdue` | INTEGER | YES | | |
| `manually_marked_as_npa` | BOOLEAN | NO | Default: false | Manual NPA override |
| `currently_npa` | BOOLEAN | NO | Default: false | Computed NPA status |
| `curation_phase_in_days` | INTEGER | YES | | |
| `lenco_unlmtd_plan_references` | JSONB | YES | | Lenco Unlimited refs |
| `snapshotted_delivery_address_id` | BIGINT | YES | FK | |
| `snapshotted_billing_address_id` | BIGINT | YES | FK | |
| `is_migrated_for_evolve` | BOOLEAN | NO | Default: false | |
| `migration_details` | JSONB | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `plans` ← `orders` (one-to-many)
- `plans` ← `items` (one-to-many)
- `plans` ← `bundles` (one-to-many)
- `plans` ← `returns` (one-to-many via `returns.plan_id`)
- `plans` ← `unlmtd_swaps` (one-to-many)
- `plans` ← `penalty` (one-to-many, where `product_entity_type = 'PLAN'`)

---

### bundles

A group of items sold together (e.g., bedroom set = bed + side table + wardrobe).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `name` | VARCHAR | NO | | Bundle name |
| `state` | VARCHAR | NO | ENUM: BundleState | |
| `acquisition_type` | VARCHAR | NO | ENUM: AcquisitionType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `order_id` | BIGINT | NO | FK → orders | |
| `plan_id` | BIGINT | NO | FK → plans | |
| `user_id` | BIGINT | NO | | |
| `delivery_address_id` | BIGINT | NO | | |
| `catalog_bundle_id` | BIGINT | NO | | Catalog reference |
| `hsn_code` | VARCHAR | NO | | |
| `image_url_snapshot` | VARCHAR | NO | | |
| `tenure_in_months` | INTEGER | NO | Default: 0 | |
| `tenure_start_date` | DATE | YES | | |
| `tenure_end_date` | DATE | YES | | |
| `charged_till_date` | DATE | YES | | |
| `activation_date` | DATE | YES | | |
| `pricing_details` | JSONB | YES | | |
| `current_pricing_details` | JSONB | YES | | |
| `payment_details` | JSONB | NO | | |
| `offers_snapshot` | JSONB | NO | | |
| `user_details` | JSONB | NO | | |
| `renewal_pricing_details` | JSONB | NO | | Post-renewal pricing |
| `renewal_payment_details` | JSONB | NO | | |
| `renewal_offers_snapshot` | JSONB | NO | | |
| `renewal_overdue_cycle_start_date` | DATE | YES | | |
| `renewal_overdue_cycle_end_date` | DATE | YES | | |
| `months_since_renewal_overdue` | INTEGER | YES | | |
| `currently_npa` | BOOLEAN | NO | Default: false | |
| `damage_waiver_policy` | JSONB | NO | | |
| `cancellation_refund_policy` | JSONB | NO | | |
| `refund_hold_back_period_in_minutes` | BIGINT | YES | | |
| `is_autopay_enabled` | BOOLEAN | NO | Default: false | |
| `line_of_product` | VARCHAR | YES | ENUM: LineOfProduct | |
| `product_group_id` | BIGINT | YES | | |
| `is_migrated_for_evolve` | BOOLEAN | NO | Default: false | |
| `migration_details` | JSONB | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `bundles` → `orders` (many-to-one via `order_id`)
- `bundles` → `plans` (many-to-one via `plan_id`)
- `bundles` ← `items` (one-to-many, `items.bundle_id`)

---

### items

Individual physical product being rented (e.g., a specific sofa, washing machine).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `name` | VARCHAR | NO | | Product name |
| `state` | VARCHAR | YES | ENUM: ItemState | Core lifecycle state |
| `acquisition_type` | VARCHAR | NO | ENUM: AcquisitionType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `order_id` | BIGINT | YES | FK → orders | |
| `plan_id` | BIGINT | YES | FK → plans | |
| `bundle_id` | BIGINT | YES | FK → bundles | |
| `composite_item_id` | BIGINT | YES | FK → composite_items | |
| `user_id` | BIGINT | NO | | |
| `delivery_address_id` | BIGINT | NO | | |
| `catalog_item_id` | BIGINT | NO | | Catalog reference |
| `hsn_code` | VARCHAR | NO | | |
| `image_url_snapshot` | VARCHAR | NO | | |
| `tenure_in_months` | INTEGER | NO | Default: 0 | |
| `tenure_start_date` | DATE | YES | | |
| `tenure_end_date` | DATE | YES | | |
| `charged_till_date` | DATE | YES | | Billing watermark |
| `delivery_date` | DATE | YES | | Scheduled delivery |
| `dispatch_date` | DATE | YES | | |
| `fulfillment_date` | DATE | YES | | Actual delivery |
| `activation_date` | DATE | YES | | |
| `pickup_date` | DATE | YES | | Return pickup |
| `fulfillment_id` | BIGINT | YES | | Logistics reference |
| `stock_commitment_id` | BIGINT | YES | | Warehouse reservation |
| `capacity_commitment_id` | BIGINT | YES | | Delivery slot |
| `pricing_details` | JSONB | NO | | Original pricing |
| `current_pricing_details` | JSONB | NO | | Live pricing |
| `payment_details` | JSONB | YES | | |
| `offers_snapshot` | JSONB | YES | | |
| `user_details` | JSONB | NO | | |
| `availability_details_snapshot` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `warranty_policy_snapshot` | JSONB | YES | | |
| `abb_policy_snapshot` | JSONB | YES | | |
| `renewal_pricing_details` | JSONB | NO | | |
| `renewal_payment_details` | JSONB | NO | | |
| `renewal_offers_snapshot` | JSONB | NO | | |
| `renewal_overdue_cycle_start_date` | DATE | YES | | |
| `renewal_overdue_cycle_end_date` | DATE | YES | | |
| `months_since_renewal_overdue` | INTEGER | YES | | |
| `manually_marked_as_npa` | BOOLEAN | NO | Default: false | |
| `currently_npa` | BOOLEAN | NO | Default: false | |
| `damage_waiver_policy` | JSONB | NO | | |
| `cancellation_refund_policy` | JSONB | YES | | |
| `refund_hold_back_period_in_minutes` | BIGINT | YES | | |
| `is_autopay_enabled` | BOOLEAN | NO | Default: false | |
| `service_deficiency_in_days` | INTEGER | NO | Default: 0 | Days without service |
| `line_of_product` | VARCHAR | YES | ENUM: LineOfProduct | |
| `product_group_id` | BIGINT | YES | | |
| `current_unlmtd_swap_id` | BIGINT | YES | FK → unlmtd_swaps | Active UNLMTD swap |
| `originating_unlmtd_swap_id` | BIGINT | YES | FK → unlmtd_swaps | Swap that created this item |
| `snapshotted_delivery_address_id` | BIGINT | YES | FK | |
| `is_migrated_for_evolve` | BOOLEAN | NO | Default: false | |
| `migration_details` | JSONB | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `items` → `orders` (many-to-one)
- `items` → `plans` (many-to-one)
- `items` → `bundles` (many-to-one)
- `items` → `unlmtd_swaps` (many-to-one, current + originating)
- `items` ← `return_items` (one-to-many)
- `items` ← `service_requests` (one-to-many)
- `items` ← `replacements` (one-to-many)

---

### attachments

Ancillary product tied to a composite item (e.g., mattress protector with a bed).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `name` | VARCHAR | NO | | |
| `state` | VARCHAR | YES | ENUM: AttachmentState | |
| `acquisition_type` | VARCHAR | NO | ENUM: AcquisitionType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `order_id` | BIGINT | NO | FK → orders | |
| `composite_item_id` | BIGINT | NO | FK → composite_items | |
| `user_id` | BIGINT | NO | | |
| `delivery_address_id` | BIGINT | NO | | |
| `catalog_item_id` | BIGINT | NO | | |
| `hsn_code` | VARCHAR | NO | | |
| `image_url_snapshot` | VARCHAR | NO | | |
| `tenure_in_months` | INTEGER | NO | Default: 0 | |
| `tenure_start_date` | DATE | YES | | |
| `tenure_end_date` | DATE | YES | | |
| `charged_till_date` | DATE | YES | | |
| `delivery_date` | DATE | YES | | |
| `dispatch_date` | DATE | YES | | |
| `fulfillment_date` | DATE | YES | | |
| `activation_date` | DATE | YES | | |
| `pickup_date` | DATE | YES | | |
| `fulfillment_id` | BIGINT | YES | | |
| `stock_commitment_id` | BIGINT | YES | | |
| `capacity_commitment_id` | BIGINT | YES | | |
| `pricing_details` | JSONB | NO | | |
| `current_pricing_details` | JSONB | NO | | |
| `payment_details` | JSONB | YES | | |
| `offers_snapshot` | JSONB | NO | | |
| `user_details` | JSONB | NO | | |
| `renewal_pricing_details` | JSONB | NO | | |
| `renewal_payment_details` | JSONB | NO | | |
| `renewal_offers_snapshot` | JSONB | NO | | |
| `renewal_overdue_cycle_start_date` | DATE | YES | | |
| `renewal_overdue_cycle_end_date` | DATE | YES | | |
| `months_since_renewal_overdue` | INTEGER | YES | | |
| `manually_marked_as_npa` | BOOLEAN | NO | Default: false | |
| `currently_npa` | BOOLEAN | NO | Default: false | |
| `damage_waiver_policy` | JSONB | NO | | |
| `cancellation_refund_policy` | JSONB | NO | | |
| `service_deficiency_in_days` | INTEGER | NO | Default: 0 | |
| `line_of_product` | VARCHAR | YES | ENUM: LineOfProduct | |
| `product_group_id` | BIGINT | YES | | |
| `snapshotted_delivery_address_id` | BIGINT | NO | FK | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `attachments` → `orders` (many-to-one)
- `attachments` → `composite_items` (many-to-one)

---

### returns

A customer-initiated return of one or more products.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | | |
| `state` | VARCHAR | NO | ENUM: ReturnState | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `placed_by` | VARCHAR | NO | | |
| `plan_id` | BIGINT | YES | FK → plans | |
| `settlement_id` | BIGINT | YES | FK → settlements | |
| `user_details` | JSONB | NO | | |
| `payment_details` | JSONB | NO | | Refund payment details |
| `serviceability_master` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `fc_configuration` | JSONB | NO | | Fulfillment center config |
| `refund_request_id` | VARCHAR | YES | | External refund ref |
| `is_marked_as_emergency` | BOOLEAN | NO | Default: false | |
| `is_sfd_selected` | BOOLEAN | NO | | |
| `is_opted_for_early_fulfillment` | BOOLEAN | NO | | |
| `sfd_captured_at` | TIMESTAMP | YES | | |
| `snapshotted_pickup_address_id` | BIGINT | YES | FK | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `returns` → `plans` (many-to-one)
- `returns` → `settlements` (many-to-one)
- `returns` ← `return_items` (one-to-many)

---

### return_items

Individual product being returned within a return request.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: ReturnItemState | |
| `return_id` | BIGINT | YES | FK → returns | |
| `item_id` | BIGINT | YES | FK → items | |
| `return_bundle_id` | BIGINT | YES | FK → return_bundles | |
| `return_composite_item_id` | BIGINT | YES | FK | |
| `fulfillment_id` | BIGINT | YES | | Logistics pickup ref |
| `capacity_commitment_id` | BIGINT | YES | | |
| `fulfillment_date` | DATE | YES | | Actual pickup date |
| `selected_fulfillment_date` | DATE | YES | | |
| `rent_to_purchase_pricing_quote` | JSONB | YES | | Buyout pricing |
| `settlement_details` | JSONB | YES | | Damage/deposit info |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `return_items` → `returns` (many-to-one)
- `return_items` → `items` (many-to-one)

---

### swaps

Customer swapping an existing product for a different one (standard swap, not UNLMTD).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `state` | VARCHAR | NO | ENUM: SwapState | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `user_id` | BIGINT | NO | | |
| `cart_id` | BIGINT | YES | | |
| `payment_id` | BIGINT | YES | UNIQUE | |
| `source` | JSONB | NO | | CheckoutSourceDetails |
| `placed_by` | VARCHAR | NO | | |
| `user_details` | JSONB | NO | | |
| `payment_details` | JSONB | NO | | |
| `cart_payment_breakup` | JSONB | YES | | |
| `offers_snapshot` | JSONB | NO | | |
| `serviceability_master` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `fc_configuration` | JSONB | YES | | |
| `selected_fulfillment_date` | DATE | YES | | |
| `payment_attempts_count` | INTEGER | NO | Default: 0 | |
| `is_sfd_selected` | BOOLEAN | NO | | |
| `is_opted_for_early_fulfillment` | BOOLEAN | NO | Default: false | |
| `sfd_captured_at` | TIMESTAMP | YES | | |
| `snapshotted_billing_address_id` | BIGINT | YES | FK | |
| `created_by` | VARCHAR | YES | | |
| `updated_by` | VARCHAR | YES | | |
| `cancelled_at` | TIMESTAMP | YES | | |
| `cancelled_by` | VARCHAR | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `swaps` ← `swap_pairs` (one-to-many) — old item ↔ new item mappings
- `swaps` ← `swap_items` (one-to-many)

---

### settlements

schema: **sms**

Financial settlement for a user action (return refund, damage charge, etc.).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | YES | | |
| `state` | VARCHAR | NO | ENUM: SettlementState | |
| `type` | VARCHAR | NO | ENUM: SettlementType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `user_id` | BIGINT | NO | | |
| `originating_flow` | VARCHAR | NO | ENUM: OriginatingFlow | |
| `linked_user_action_type` | VARCHAR | YES | ENUM | |
| `linked_user_action_id` | BIGINT | YES | | |
| `payment_id` | BIGINT | NO | | |
| `payment_details` | JSONB | NO | | |
| `payment_type` | VARCHAR | NO | ENUM: PaymentType | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `settlements` ← `settlement_products` (one-to-many)
- `settlements` ← `returns` (one-to-many via `returns.settlement_id`)

---

### renewals

schema: **sms**

A subscription renewal event — extending the tenure of a plan, bundle, or item.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `state` | VARCHAR | NO | ENUM: RenewalState | |
| `type` | VARCHAR | NO | ENUM: RenewalType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `entity_type` | VARCHAR | NO | ENUM: RenewableEntityType | PLAN, BUNDLE, or ITEM |
| `entity_id` | BIGINT | NO | Polymorphic FK | → plans/bundles/items |
| `renewal_transaction_id` | BIGINT | YES | FK → renewal_transactions | |
| `applicable_on` | DATE | NO | | Date renewal takes effect |
| `applied_on` | DATE | YES | | Date actually applied |
| `cancellable_until` | DATE | NO | | Deadline to cancel |
| `tenure_in_months` | INTEGER | NO | | New tenure period |
| `pricing_details` | JSONB | YES | | |
| `payment_details` | JSONB | YES | | |
| `catalog_plan_snapshot` | JSONB | YES | | |
| `offers_snapshot` | JSONB | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `renewals` → `renewal_transactions` (many-to-one)
- `renewals` → plans/bundles/items (polymorphic via `entity_type` + `entity_id`)

---

### renewal_transactions

schema: **sms**

Groups one or more renewals into a single payment transaction.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: RenewalTransactionState | |
| `type` | VARCHAR | NO | ENUM: RenewalTransactionType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `user_id` | BIGINT | NO | | |
| `payment_id` | BIGINT | NO | | |
| `payment_details` | JSONB | NO | | |
| `offers_snapshot` | JSONB | NO | | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `created_by` | VARCHAR | NO | | |
| `failure_reason` | VARCHAR | YES | | |
| `failure_source` | VARCHAR | YES | ENUM: FailureSource | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `renewal_transactions` ← `renewals` (one-to-many)

---

### penalty

Penalties charged for early termination, damage, or other violations.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `state` | VARCHAR | NO | ENUM: PenaltyState | |
| `type` | VARCHAR | NO | ENUM: PenaltyType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `product_entity_type` | VARCHAR | NO | ENUM: RenewableEntityType | |
| `product_entity_id` | BIGINT | NO | Polymorphic FK | → plans/bundles/items |
| `user_id` | BIGINT | NO | | |
| `user_details` | JSONB | NO | | |
| `pricing_details` | JSONB | NO | | Original penalty amount |
| `current_pricing_details` | JSONB | NO | | After waivers |
| `start_date` | DATE | NO | | Penalty period start |
| `end_date` | DATE | NO | | Penalty period end |
| `payment_id` | BIGINT | YES | | |
| `payment_details` | JSONB | YES | | |
| `paid_on` | TIMESTAMP | YES | | |
| `payment_originating_user_action_type` | VARCHAR | YES | ENUM | |
| `payment_originating_user_action_id` | BIGINT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `penalty` → plans/bundles/items (polymorphic via `product_entity_type` + `product_entity_id`)
- `penalty` ← `penalty_waivers` (one-to-many)

---

### penalty_waivers

Partial or full waiver applied to a penalty.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `waived_penalty_id` | BIGINT | NO | FK → penalty | Original penalty |
| `new_penalty_id` | BIGINT | YES | FK → penalty | Replacement penalty (if partial) |
| `type` | VARCHAR | NO | ENUM: PenaltyWaiverType | |
| `original_penalty_amount` | DECIMAL | NO | | |
| `waiver_amount` | DECIMAL | NO | | |
| `waived_by` | VARCHAR | NO | | Agent who approved |
| `waived_on` | TIMESTAMP | NO | | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `waiver_reason` | VARCHAR | NO | ENUM: PenaltyWaiverReason | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### npa_markings

Audit trail for NPA (Non-Performing Asset) status changes.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `entity_type` | VARCHAR | NO | ENUM: EntityType | |
| `entity_id` | BIGINT | NO | | |
| `previous_value` | BOOLEAN | NO | | Was NPA before |
| `new_value` | BOOLEAN | NO | | Is NPA now |
| `reason` | VARCHAR | NO | ENUM: NpaMarkingReason | |
| `performed_by` | VARCHAR | NO | | |
| `performed_at` | TIMESTAMP | NO | | |
| `user_id` | BIGINT | YES | | |
| `user_details` | JSONB | YES | | |

---

### disputes

schema: **sms**

Customer disputes about billing, quality, or service.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | YES | | |
| `state` | VARCHAR | YES | ENUM: DisputeState | |
| `category` | VARCHAR | YES | ENUM: DisputeCategory | |
| `vertical` | VARCHAR | YES | ENUM: Vertical | |
| `user_id` | BIGINT | YES | | |
| `customer_identifier` | VARCHAR | YES | | |
| `assigned_to` | VARCHAR | YES | | Agent handling dispute |
| `dispute_originating_flow` | VARCHAR | NO | ENUM: DisputeOriginatingFlow | |
| `config_sla_in_days` | BIGINT | YES | | Expected resolution time |
| `actual_resolution_time_in_days` | BIGINT | YES | | |
| `closed_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `disputes` ← `disputed_products` (one-to-many)

---

### disputed_products

schema: **sms**

Individual products within a dispute.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `dispute_id` | BIGINT | NO | FK → disputes | |
| `state` | VARCHAR | YES | ENUM: DisputedProductState | |
| `resolution_type` | VARCHAR | YES | ENUM: DisputedProductResolutionType | |
| `product_entity_type` | VARCHAR | YES | ENUM: EntityType | |
| `product_entity_id` | BIGINT | YES | | |
| `metadata` | JSONB | YES | | |
| `closed_by` | VARCHAR | YES | | |
| `closed_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### service_requests

schema: **sms**

Repair/service requests for items with defects or damage.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | YES | | |
| `state` | VARCHAR | NO | ENUM: ServiceRequestState | |
| `type` | VARCHAR | NO | ENUM: ServiceRequestType | |
| `origin` | VARCHAR | NO | ENUM: ServiceRequestOrigin | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `item_id` | BIGINT | NO | FK → items | |
| `attachment_id` | BIGINT | NO | FK → attachments | |
| `plan_id` | BIGINT | YES | | |
| `replacement_id` | BIGINT | YES | FK → replacements | |
| `sla_in_days` | INTEGER | NO | | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `fulfillment_mode` | VARCHAR | NO | ENUM: ServiceRequestFulfillmentMode | |
| `service_deficiency_in_days` | INTEGER | NO | Default: 0 | |
| `fulfilled_at` | TIMESTAMP | YES | | |
| `fulfillment_center_id` | BIGINT | YES | | |
| `fulfillment_date` | DATE | YES | | |
| `service_activity_id` | BIGINT | YES | | |
| `capacity_commitment_id` | BIGINT | YES | | |
| `media_urls` | TEXT[] | YES | | Photos of damage |
| `user_details` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `serviceability_master` | JSONB | NO | | |
| `created_by` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### replacements

schema: **sms**

Replacement of a defective item with a new one.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | YES | | |
| `state` | VARCHAR | NO | ENUM: ReplacementState | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `item_id` | BIGINT | NO | FK → items | Original item |
| `attachment_id` | BIGINT | NO | FK → attachments | |
| `plan_id` | BIGINT | YES | | |
| `sla_in_days` | INTEGER | NO | | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `service_deficiency_in_days` | INTEGER | NO | Default: 0 | |
| `fulfilled_at` | TIMESTAMP | YES | | |
| `media_urls` | TEXT[] | YES | | |
| `user_details` | JSONB | NO | | |
| `serviceability_master` | JSONB | NO | | |
| `availability_details_snapshot` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `enrichments` | TEXT[] | YES | | |
| `is_sfd_selected` | BOOLEAN | NO | | |
| `is_opted_for_early_fulfillment` | BOOLEAN | NO | | |
| `sfd_captured_at` | TIMESTAMP | YES | | |
| `created_by` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### cart_checkouts

schema: **sms**

Tracks the checkout session before an order is placed.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: CartCheckoutState | |
| `cart_id` | BIGINT | NO | UNIQUE | |
| `payment_id` | BIGINT | YES | UNIQUE | |
| `placed_by` | VARCHAR | NO | | |
| `source` | JSONB | NO | | CheckoutSourceDetails |
| `payment_details` | JSONB | YES | | |
| `user_details` | JSONB | NO | | |
| `offers_snapshot` | JSONB | NO | | |
| `experiments` | JSONB | NO | Default: [] | A/B test flags |
| `payment_attempts_count` | INTEGER | YES | Default: 0 | |
| `is_migrated_for_evolve` | BOOLEAN | NO | Default: false | |
| `migration_details` | JSONB | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `cart_checkouts` ← `orders` (one-to-many)

---

### tenure_adjustments

schema: **sms**

Adjustments to subscription tenure (extensions, reductions).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: TenureAdjustmentState | |
| `type` | VARCHAR | NO | ENUM: TenureAdjustmentType | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `user_id` | BIGINT | NO | | |
| `product_entity_type` | VARCHAR | NO | ENUM | |
| `product_entity_id` | BIGINT | NO | | |
| `current_tenure_start_date` | DATE | NO | | Before adjustment |
| `current_tenure_end_date` | DATE | NO | | |
| `adjusted_tenure_start_date` | DATE | NO | | After adjustment |
| `adjusted_tenure_end_date` | DATE | NO | | |
| `internal_reference_entity_type` | VARCHAR | NO | ENUM: EntityType | |
| `internal_reference_entity_id` | BIGINT | NO | | |
| `applied_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### unlmtd_swaps

Lenco Unlimited swap — swap items within an UNLMTD subscription.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `state` | VARCHAR | NO | ENUM: UnlmtdSwapState | |
| `plan_id` | BIGINT | NO | FK → plans | |
| `value_added_service_id` | BIGINT | NO | FK → value_added_services | |
| `source` | VARCHAR | NO | ENUM: CheckoutSourceType | |
| `user_details` | JSONB | NO | | |
| `selected_fulfillment_date` | DATE | YES | | |
| `snapshotted_address_id` | BIGINT | NO | FK | |
| `serviceability_master` | JSONB | NO | | |
| `logistics_attributes_snapshot` | JSONB | NO | | |
| `fc_configuration` | JSONB | NO | | |
| `is_sfd_selected` | BOOLEAN | NO | | |
| `is_opted_for_early_fulfillment` | BOOLEAN | NO | | |
| `sfd_captured_at` | TIMESTAMP | YES | | |
| `created_by` | VARCHAR | NO | | |
| `updated_by` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `unlmtd_swaps` → `plans` (many-to-one)
- `unlmtd_swaps` ← `items` (one-to-many, via `current_unlmtd_swap_id`)

---

### product_concerns

Customer-raised product quality concerns (defects, breakdowns).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `display_id` | VARCHAR | NO | UNIQUE | |
| `catalog_id` | BIGINT | NO | UNIQUE | Plutus ticket ref |
| `state` | VARCHAR | NO | ENUM: ProductConcernState | |
| `origin` | VARCHAR | NO | ENUM: ProductConcernOrigin | |
| `vertical` | VARCHAR | NO | ENUM: Vertical | |
| `product_type` | VARCHAR | NO | ENUM: ProductConcernProductType | |
| `product_id` | BIGINT | NO | | |
| `plan_id` | BIGINT | YES | FK → plans | |
| `plutus_concern_category_name` | VARCHAR | NO | | Category from Plutus |
| `is_escalated` | BOOLEAN | NO | Default: false | |
| `reopened_count` | BIGINT | NO | Default: 0 | |
| `additional_info_required_count` | BIGINT | NO | Default: 0 | |
| `resolved_at` | TIMESTAMP | YES | | |
| `tags` | JSONB | YES | Default: [] | |
| `brand_of_appliance` | VARCHAR | YES | Default: "NA" | |
| `user_details` | JSONB | NO | | |
| `snapshotted_address_id` | BIGINT | NO | FK | |
| `created_by` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### value_added_services

schema: **sms**

VAS add-ons (e.g., Lenco Unlimited, damage waiver) attached to orders/renewals.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `user_action_id` | BIGINT | NO | FK | Polymorphic parent |
| `entity_id` | BIGINT | YES | FK | Product it applies to |
| Various VAS-specific fields | JSONB | | | Pricing, config |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### events (SMS)

Domain events emitted by state transitions.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `name` | VARCHAR | NO | ENUM: EventName | |
| `data` | JSONB | NO | | Event payload |
| `created_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `events` ← `state_transitions` (one-to-many)
- `events` ← `side_effects` (one-to-many)

---

### side_effects

Async actions triggered by state transitions (Kafka publishing, notifications, etc.).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `name` | VARCHAR | NO | ENUM: SideEffectName | |
| `state` | VARCHAR | NO | ENUM: SideEffectState | |
| `state_transition_id` | BIGINT | YES | FK → state_transitions | |
| `event_id` | BIGINT | YES | | |
| `execution_type` | VARCHAR | YES | ENUM | Default: ASYNCHRONOUS |
| `input` | JSONB | NO | | |
| `output` | JSONB | NO | | |
| `error_details` | JSONB | NO | | |
| `dependency_info` | JSONB | NO | | |
| `kafka_key` | VARCHAR | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

## Furbooks — Double-Entry Bookkeeping

### invoiceable_groups

Groups products under a single billing entity (one per order, maps to customer + address).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `root_invoiceable_entity_genogram_id` | BIGINT | YES | FK → invoiceable_entity_genograms | |
| `delivery_address_snapshot_id` | BIGINT | NO | FK → address_snapshots | |
| `billing_address_snapshot_id` | BIGINT | NO | FK → address_snapshots | |
| `supplier_address_snapshot_id` | BIGINT | NO | FK → address_snapshots | |
| `customer_name` | VARCHAR(255) | NO | | |
| `customer_email_id` | VARCHAR(255) | NO | | |
| `customer_contact_number` | VARCHAR(20) | NO | | |
| `customer_identifier` | VARCHAR(255) | NO | | Phone number |
| `customer_gstin` | VARCHAR(255) | YES | | |
| `city_id` | INTEGER | YES | | |
| `user_id` | BIGINT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `invoiceable_groups` → `address_snapshots` (delivery, billing, supplier)
- `invoiceable_groups` ← `invoiceable_entity_genograms` (one-to-many)
- `invoiceable_groups` ← `invoice_schedules` (one-to-many)
- `invoiceable_groups` ← `revenue_recognition_schedules` (one-to-many)

---

### invoiceable_entity_genograms

Tree structure mapping SMS products (plan → bundle → item → attachment) into Furbooks billing hierarchy.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `invoiceable_entity_id` | BIGINT | NO | | SMS entity ID |
| `invoiceable_entity_type` | VARCHAR(255) | NO | ENUM: InvoiceableEntityType | PLAN, BUNDLE, ITEM, ATTACHMENT |
| `invoiceable_entity_name` | VARCHAR(255) | NO | | Product name |
| `catalog_reference_type` | VARCHAR(255) | NO | ENUM: CatalogReferenceType | |
| `catalog_reference_id` | BIGINT | NO | | |
| `hsn_code` | VARCHAR(255) | YES | | |
| `invoiceable_group_id` | BIGINT | NO | FK → invoiceable_groups | |
| `parent_id` | BIGINT | YES | FK → self | Parent node |
| `root_parent_id` | BIGINT | YES | FK → self | Root of tree |
| `display_type` | VARCHAR(50) | NO | ENUM: GenogramNodeDisplayType | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### address_snapshots

Immutable snapshot of addresses at time of billing.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `reference_id` | VARCHAR(255) | YES | | Source address ID |
| `type` | VARCHAR(70) | NO | ENUM: AddressType | DELIVERY, BILLING, SUPPLIER |
| `name` | VARCHAR(255) | NO | | |
| `address` | TEXT | YES | | |
| `city` | VARCHAR(255) | NO | | |
| `state` | VARCHAR(255) | NO | | |
| `country` | VARCHAR(255) | NO | | |
| `pincode` | INTEGER | NO | | |
| `contact_number` | VARCHAR(20) | NO | | |
| `email_id` | VARCHAR(255) | NO | | |
| `gstin` | VARCHAR(255) | YES | | |
| `gst_state_code` | VARCHAR(20) | YES | | For IGST vs CGST+SGST |
| `place_of_supply` | VARCHAR(255) | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### invoice_schedules

Defines how an SMS product gets billed over its tenure (monthly cycles).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `accountable_entity_id` | BIGINT | NO | | SMS product ID |
| `accountable_entity_type` | VARCHAR(255) | NO | ENUM: AccountableEntityType | ITEM, BUNDLE, PLAN, ATTACHMENT |
| `start_date` | DATE | YES | | |
| `end_date` | DATE | YES | | |
| `state` | VARCHAR(255) | NO | ENUM: InvoiceScheduleState | |
| `invoiceable_group_id` | BIGINT | NO | FK → invoiceable_groups | |
| `number_of_invoice_cycles` | INTEGER | NO | | Total cycles in schedule |
| `external_reference_type` | VARCHAR(255) | NO | ENUM: ExternalReferenceType | ORDER, RENEWAL, SWAP |
| `external_reference_id` | BIGINT | NO | | |
| `external_reference_display_id` | VARCHAR(255) | NO | | |
| `invoicing_frequency` | VARCHAR(50) | NO | ENUM: InvoicingFrequency | MONTHLY, ONESHOT |
| `monetary_components` | JSONB | NO | | Rent, tax, DW amounts |
| `city_id` | INTEGER | NO | | |
| `vertical` | VARCHAR(50) | NO | ENUM: Vertical | |
| `revenue_recognition_type` | VARCHAR | NO | ENUM: RevenueRecognitionType | |
| `enrichment_id` | BIGINT | YES | FK → enrichments | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `invoice_schedules` → `invoiceable_groups` (many-to-one)
- `invoice_schedules` ← `invoice_cycles` (one-to-many)

---

### invoice_cycles

**⚠️ Soft-deleted:** `WHERE deleted_at IS NULL`

Individual billing cycle within a schedule (one per month typically).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `invoice_schedule_id` | BIGINT | NO | FK → invoice_schedules | |
| `accountable_entity_id` | BIGINT | NO | | SMS product ID |
| `accountable_entity_type` | VARCHAR(255) | NO | ENUM: AccountableEntityType | |
| `start_date` | DATE | NO | | Cycle period start |
| `end_date` | DATE | NO | | Cycle period end |
| `state` | VARCHAR(255) | NO | ENUM: InvoiceCycleState | CREATED, READY_TO_BE_INVOICED, INVOICED, CANCELLED |
| `to_be_invoiced_on` | DATE | YES | | Scheduled invoice date |
| `invoiced_at` | TIMESTAMP | YES | | |
| `invoiceable_group_id` | BIGINT | NO | FK → invoiceable_groups | |
| `invoice_id` | BIGINT | YES | FK → invoices | |
| `external_reference_type` | VARCHAR(255) | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `external_reference_display_id` | VARCHAR(255) | NO | | |
| `city_id` | INTEGER | NO | | |
| `monetary_components` | JSONB | NO | | taxableAmount, postTaxAmount, tax |
| `vertical` | VARCHAR(50) | NO | ENUM: Vertical | |
| `revenue_recognition_type` | VARCHAR | NO | ENUM: RevenueRecognitionType | |
| `source_provisional_cycle_id` | BIGINT | YES | FK → provisional_invoice_cycles | UNIQUE |
| `deleted_at` | TIMESTAMP | YES | | Soft delete marker |
| `deleted_invoice_cycle_id` | BIGINT | YES | | Original ID before deletion |
| `enrichment_id` | BIGINT | YES | FK → enrichments | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `invoice_cycles` → `invoice_schedules` (many-to-one)
- `invoice_cycles` → `invoiceable_groups` (many-to-one)
- `invoice_cycles` → `invoices` (many-to-one)
- `invoice_cycles` → `provisional_invoice_cycles` (one-to-one)
- `invoice_cycles` ← `outstandings` (one-to-one)

---

### provisional_invoice_cycles

Pre-invoicing cycle for penalty/outstanding amounts before formal invoicing.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_display_id` | VARCHAR | NO | | |
| `start_date` | DATE | NO | | |
| `end_date` | DATE | NO | | |
| `original_amount` | DECIMAL(22,2) | NO | | |
| `waived_amount` | DECIMAL(22,2) | NO | Default: 0 | |
| `paid_amount` | DECIMAL(22,2) | NO | Default: 0 | |
| `original_monetary_components` | JSONB | NO | | |
| `current_monetary_components` | JSONB | NO | | After waivers |
| `state` | VARCHAR | NO | ENUM: ProvisionalCycleState | |
| `converted_at` | TIMESTAMP | YES | | When converted to real IC |
| `payment_id` | BIGINT | YES | | |
| `user_id` | BIGINT | NO | | |
| `customer_identifier` | VARCHAR | NO | | |
| `vertical` | VARCHAR | NO | ENUM | |
| `city_id` | INTEGER | NO | | |
| `invoiceable_group_id` | BIGINT | YES | FK → invoiceable_groups | |
| `converted_invoice_cycle_id` | BIGINT | YES | FK → invoice_cycles | UNIQUE |
| `enrichment_id` | BIGINT | YES | FK → enrichments | |
| `version` | BIGINT | NO | | Optimistic locking |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### provisional_invoice_cycle_waivers

Waivers applied to provisional invoice cycles.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `provisional_cycle_id` | BIGINT | NO | FK → provisional_invoice_cycles | |
| `waiver_amount` | DECIMAL(22,2) | NO | | |
| `reason` | VARCHAR | NO | | |
| `waived_by` | VARCHAR | NO | | |
| `description` | TEXT | NO | | |
| `monetary_components_before` | JSONB | NO | | |
| `monetary_components_after` | JSONB | NO | | |
| `vertical` | VARCHAR | NO | ENUM | |
| `customer_identifier` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### revenue_recognition_schedules

Defines how revenue is recognized over a product's lifecycle.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `accountable_entity_id` | BIGINT | NO | | SMS product ID |
| `accountable_entity_type` | VARCHAR(255) | NO | ENUM | |
| `recognition_type` | VARCHAR(255) | NO | ENUM: RevenueRecognitionType | MONTHLY, ONESHOT |
| `start_date` | DATE | NO | | |
| `end_date` | DATE | NO | | |
| `state` | VARCHAR(255) | NO | ENUM: RevenueRecognitionScheduleState | |
| `invoiceable_group_id` | BIGINT | NO | FK → invoiceable_groups | |
| `external_reference_type` | VARCHAR(255) | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `recognition_frequency` | VARCHAR(50) | NO | ENUM: RevenueRecognitionFrequency | |
| `monetary_components` | JSONB | NO | | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `enrichment_id` | BIGINT | YES | FK → enrichments | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `revenue_recognition_schedules` → `invoiceable_groups` (many-to-one)
- `revenue_recognition_schedules` ← `revenue_recognitions` (one-to-many)

---

### revenue_recognitions

**⚠️ Soft-deleted:** `WHERE deleted_at IS NULL`

Individual revenue recognition entry — one per month per product.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `recognition_type` | VARCHAR(255) | NO | ENUM | |
| `revenue_recognition_schedule_id` | BIGINT | NO | FK → revenue_recognition_schedules | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR(255) | NO | ENUM | |
| `start_date` | DATE | NO | | Recognition period start |
| `end_date` | DATE | NO | | Recognition period end |
| `state` | VARCHAR(255) | NO | ENUM: RevenueRecognitionState | FUTURE, PROCESSED, CANCELLED |
| `to_be_recognised_on` | DATE | NO | | Scheduled recognition date |
| `recognised_at` | TIMESTAMP | YES | | |
| `invoiceable_group_id` | BIGINT | NO | FK → invoiceable_groups | |
| `external_reference_type` | VARCHAR(255) | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `city_id` | INTEGER | NO | | |
| `monetary_components` | JSONB | NO | | taxableAmount, postTaxAmount, tax |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `deleted_at` | TIMESTAMP | YES | | Soft delete marker |
| `deleted_revenue_recognition_id` | BIGINT | YES | | |
| `enrichment_id` | BIGINT | YES | FK → enrichments | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### invoices

**⚠️ Soft-cancelled:** `WHERE cancelled_at IS NULL`

Generated tax invoices sent to customers.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `serial_code` | VARCHAR(16) | NO | | Invoice number |
| `payment_status` | VARCHAR(50) | NO | ENUM: PaymentStatus | |
| `issue_date` | DATE | NO | | |
| `description` | TEXT | YES | | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_identifier` | VARCHAR(255) | NO | | |
| `data` | JSONB | NO | | Full invoice line items |
| `s3_object_details` | JSONB | YES | | PDF storage location |
| `pdf_generated_at` | TIMESTAMP | YES | | |
| `is_migrated` | BOOLEAN | YES | Default: false | |
| `is_downloadable` | BOOLEAN | YES | Default: true | |
| `cancelled_by` | VARCHAR | YES | | |
| `cancelled_at` | TIMESTAMP | YES | | |
| `cancellation_reason` | VARCHAR(50) | YES | ENUM | |
| `cancellation_notes` | TEXT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `invoices` ← `invoice_cycles` (one-to-many)
- `invoices` ← `credit_notes` (one-to-many)
- `invoices` ← `outstandings` (one-to-many)

---

### credit_notes

Credit notes issued against invoices (for waivers, cancellations).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `serial_code` | VARCHAR(16) | NO | | Credit note number |
| `invoice_id` | BIGINT | NO | FK → invoices | |
| `issue_date` | DATE | NO | | |
| `description` | TEXT | NO | | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_identifier` | VARCHAR(255) | NO | | |
| `data` | JSONB | NO | | Credit note details |
| `s3_object_details` | JSONB | YES | | |
| `pdf_generated_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### payment_receipts

Receipts issued when payments are received.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `serial_code` | VARCHAR(16) | NO | | |
| `payment_reference_id` | VARCHAR(255) | NO | | Payment gateway ref |
| `issue_date` | DATE | NO | | |
| `description` | TEXT | YES | | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_identifier` | VARCHAR(255) | NO | | |
| `data` | JSONB | NO | | |
| `s3_object_details` | JSONB | YES | | |
| `pdf_generated_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### refund_vouchers

Vouchers documenting refund transactions.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `serial_code` | VARCHAR(16) | NO | | |
| `refund_reference_id` | VARCHAR(255) | NO | | |
| `issue_date` | DATE | NO | | |
| `description` | TEXT | YES | | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_identifier` | VARCHAR(255) | NO | | |
| `data` | JSONB | NO | | |
| `s3_object_details` | JSONB | YES | | |
| `pdf_generated_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### refunds

Tracks refund lifecycle from creation to payment gateway completion.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: RefundState | |
| `vertical` | VARCHAR | NO | ENUM | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR | NO | ENUM | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `external_reference_display_id` | VARCHAR | NO | | |
| `city_id` | INTEGER | NO | | |
| `user_id` | BIGINT | YES | | |
| `customer_identifier` | VARCHAR(50) | YES | | |
| `original_payment_id` | VARCHAR | YES | | For gateway refund |
| `customer_details` | JSONB | YES | | |
| `creation_journal_entry_id` | BIGINT | NO | FK → journal_entries | |
| `completion_journal_entry_id` | BIGINT | YES | FK → journal_entries | |
| `monetary_components` | JSONB | YES | | |
| `refund_voucher_id` | BIGINT | YES | FK → refund_vouchers | |
| `refund_initiation_id` | BIGINT | YES | FK → refund_initiations | |
| `completed_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### refund_initiations

Tracks actual payment gateway refund attempts.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `user_id` | BIGINT | NO | | |
| `customer_identifier` | VARCHAR(50) | NO | | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `total_amount` | DECIMAL(19,2) | NO | | |
| `refund_service_request_id` | VARCHAR(100) | YES | | Gateway request ID |
| `status` | VARCHAR | NO | ENUM: RefundInitiationStatus | |
| `num_attempts` | INTEGER | NO | Default: 0 | |
| `request_body` | JSONB | YES | | API request |
| `response_body` | JSONB | YES | | API response |
| `initiated_at` | TIMESTAMP | YES | | |
| `processed_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### outstandings

Amounts owed by customers (generated from invoiced cycles).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `state` | VARCHAR | NO | ENUM: OutstandingState | TO_BE_SETTLED, SETTLED, WRITTEN_OFF |
| `type` | VARCHAR | NO | ENUM: OutstandingType | |
| `vertical` | VARCHAR | NO | ENUM | |
| `customer_identifier` | VARCHAR | NO | | |
| `user_id` | BIGINT | NO | | |
| `invoice_id` | BIGINT | NO | FK → invoices | |
| `invoice_cycle_id` | BIGINT | NO | FK → invoice_cycles | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR | NO | ENUM | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `city_id` | INTEGER | NO | | |
| `journal_entry_id` | BIGINT | NO | FK → journal_entries | |
| `from_date` | DATE | NO | | Period start |
| `to_date` | DATE | NO | | Period end |
| `monetary_components` | JSONB | YES | | |
| `total_amount` | DECIMAL(22,2) | NO | | Use this for aggregation |
| `source` | VARCHAR | NO | ENUM: EventSource | |
| `description` | TEXT | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `outstandings` → `invoices` (many-to-one)
- `outstandings` → `invoice_cycles` (one-to-one)
- `outstandings` → `journal_entries` (many-to-one)
- `outstandings` ← `outstanding_settlements` (one-to-many)

---

### outstanding_settlements

Payment or waiver applied against an outstanding.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `outstanding_id` | BIGINT | NO | FK → outstandings | |
| `vertical` | VARCHAR | NO | ENUM | |
| `customer_identifier` | VARCHAR | NO | | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR | NO | ENUM | |
| `city_id` | INTEGER | NO | | |
| `source` | VARCHAR | NO | ENUM: OutstandingSettlementSource | |
| `reason` | VARCHAR | NO | ENUM: OutstandingSettlementReason | |
| `monetary_components` | JSONB | YES | | |
| `total_amount` | DECIMAL(22,2) | NO | | |
| `payment_reference_id` | VARCHAR | YES | | |
| `settled_by` | VARCHAR | NO | | |
| `description` | TEXT | NO | | |
| `credit_note_id` | BIGINT | YES | FK → credit_notes | |
| `external_reference_type` | VARCHAR | YES | ENUM | |
| `external_reference_id` | BIGINT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### outstanding_waiver_limits_config

**Audited with Hibernate Envers.**

Configuration for waiver authorization limits per user.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `vertical` | VARCHAR | NO | ENUM | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `email_id` | VARCHAR | NO | | Agent email |
| `max_number_of_waivers_per_accountable_entity` | INTEGER | NO | | |
| `max_amount_per_waiver` | DECIMAL | NO | | |
| `created_by` | VARCHAR | NO | | |
| `updated_by` | VARCHAR | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### ledgers

One ledger per customer per vertical — container for all accounting entries.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_identifier` | VARCHAR(255) | NO | | Phone number |
| `customer_name` | VARCHAR(255) | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `ledgers` ← `accounts` (one-to-many)
- `ledgers` ← `journal_entries` (one-to-many)

---

### accounts

Named accounts within a ledger (e.g., Rental Revenue, Security Deposit, etc.).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `ledger_id` | BIGINT | NO | FK → ledgers | |
| `name` | VARCHAR(255) | NO | ENUM: AccountType | |
| `normal_balance` | VARCHAR(50) | NO | ENUM: NormalBalance | DEBIT or CREDIT |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### journals

Named journal types — one per business flow (e.g., DELIVERY, RETURN, RENEWAL, OUTSTANDING_SETTLEMENT).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `name` | VARCHAR(255) | NO | ENUM: JournalName | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `description` | TEXT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### journal_entries

A single accounting event — the header for a balanced set of debits and credits.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `ledger_id` | BIGINT | NO | FK → ledgers | |
| `journal_id` | BIGINT | NO | FK → journals | |
| `event_id` | BIGINT | NO | FK → events | Triggering event |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `description` | TEXT | YES | | |
| `customer_identifier` | VARCHAR(255) | NO | | |
| `customer_name` | VARCHAR(255) | NO | | |
| `entry_date` | DATE | NO | | |
| `accountable_entity_id` | BIGINT | NO | | SMS product ID |
| `accountable_entity_type` | VARCHAR(255) | NO | ENUM | |
| `external_reference_type` | VARCHAR(255) | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `internal_reference_type` | VARCHAR(255) | YES | ENUM | |
| `internal_reference_id` | BIGINT | YES | | |
| `city_id` | INTEGER | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `journal_entries` → `ledgers` (many-to-one)
- `journal_entries` → `journals` (many-to-one)
- `journal_entries` → `events` (many-to-one)
- `journal_entries` ← `journal_entry_transaction_groups` (one-to-many)
- `journal_entries` ← `journal_entry_transactions` (one-to-many)

---

### journal_entry_transaction_groups

Groups related transactions within a journal entry (e.g., rent group, tax group).

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `journal_entry_id` | BIGINT | NO | FK → journal_entries | |
| `group_amount` | DECIMAL(22,2) | NO | CHECK ≥ 0 | |
| `description` | TEXT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### journal_entry_transactions

Individual debit or credit line — the atomic unit of double-entry bookkeeping.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `journal_entry_id` | BIGINT | NO | FK → journal_entries | |
| `journal_entry_transaction_group_id` | BIGINT | NO | FK → journal_entry_transaction_groups | |
| `type` | VARCHAR(50) | NO | ENUM: JournalEntryTransactionType | DEBIT or CREDIT |
| `account_id` | BIGINT | NO | FK → accounts | |
| `description` | TEXT | YES | | |
| `amount` | DECIMAL(22,2) | NO | CHECK ≥ 0 | |
| `internal_reference_type` | VARCHAR(255) | YES | | |
| `internal_reference_id` | BIGINT | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### events (Furbooks)

Events received from SMS via Kafka — triggers journal entry creation.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `name` | VARCHAR(255) | NO | ENUM: EventName | |
| `data` | JSONB | NO | | Full event payload |
| `source` | VARCHAR(100) | NO | ENUM: EventSource | |
| `verbosity_level` | VARCHAR(50) | NO | ENUM: EventVerbosityLevel | |
| `parent_id` | BIGINT | YES | FK → self | |
| `root_parent_id` | BIGINT | YES | FK → self | |
| `vertical` | VARCHAR(50) | NO | ENUM | |
| `customer_information` | JSONB | NO | | |
| `created_by` | VARCHAR(255) | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

**Relationships:**
- `events` ← `journal_entries` (one-to-many)
- `events` → `events` (self-referencing: parent, root_parent)

---

### enrichments

Supplementary text annotations attached to billing entities.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `enrichment_code` | VARCHAR | YES | ENUM: EnrichmentCode | |
| `enrichment_text` | TEXT | YES | | |
| `created_by` | VARCHAR | NO | | |
| `created_at` | TIMESTAMP | NO | Auto | |

---

### notifications

Billing notifications to be sent to customers.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `type` | VARCHAR(255) | NO | ENUM: NotificationType | |
| `vertical` | VARCHAR(255) | NO | ENUM | |
| `customer_identifier` | VARCHAR | NO | | |
| `user_id` | BIGINT | NO | | |
| `data` | JSONB | NO | | Notification payload |
| `published_at` | TIMESTAMP | YES | | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### gst_migrations

Tracks GST rate change migrations on existing revenue recognitions and invoice cycles.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `migrated_at` | TIMESTAMP | YES | | |
| `revenue_recognition_id` | BIGINT | YES | | Original RR |
| `new_revenue_recognition_id` | BIGINT | YES | | Corrected RR |
| `invoice_cycle_id` | BIGINT | YES | | Original IC |
| `new_invoice_cycle_id` | BIGINT | YES | | Corrected IC |
| `recognition_type` | VARCHAR | NO | ENUM | |
| `accountable_entity_id` | BIGINT | NO | | |
| `accountable_entity_type` | VARCHAR | NO | ENUM | |
| `start_date` | DATE | NO | | |
| `end_date` | DATE | NO | | |
| `rr_state` | VARCHAR | YES | | |
| `vertical` | VARCHAR | NO | ENUM | |
| `to_be_recognised_on` | DATE | YES | | |
| `external_reference_type` | VARCHAR | NO | ENUM | |
| `external_reference_id` | BIGINT | NO | | |
| `og_monetary_components` | JSONB | NO | | Before migration |
| `new_monetary_components` | JSONB | YES | | After migration |
| `city_id` | INTEGER | NO | | |
| `og_gst_percentage` | DECIMAL(5,2) | NO | | |
| `og_tax_amount` | DECIMAL(15,2) | NO | | |
| `new_tax_amount` | DECIMAL(15,2) | NO | | |
| `gst_difference` | DECIMAL(15,2) | NO | | |
| `refund_initiated` | BOOLEAN | YES | Default: false | |
| `created_at` | TIMESTAMP | NO | Auto | |
| `updated_at` | TIMESTAMP | NO | Auto | |

---

### sequence_generators

Auto-increment sequences for generating document serial codes per city/year/vertical.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | BIGSERIAL | NO | PK | |
| `city_code` | VARCHAR(30) | NO | | e.g., BLR |
| `city_id` | INTEGER | NO | | |
| `city` | VARCHAR(30) | NO | | |
| `financial_year` | VARCHAR(30) | NO | | e.g., 2025-26 |
| `vertical` | VARCHAR(30) | NO | ENUM | |
| `vertical_code` | VARCHAR(30) | NO | | |
| `document_type` | VARCHAR(30) | NO | ENUM: DocumentType | INVOICE, CREDIT_NOTE, etc. |
| `document_code` | VARCHAR(2) | NO | | |
| `sequence_value` | BIGINT | NO | Default: 1 | Current counter |

---

## Entity Relationship Diagram

### SMS Core Domain

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ cart_checkouts│────▶│    orders     │────▶│    plans      │
└──────────────┘  1:N└──────┬───────┘  N:1└──────┬───────┘
                            │                     │
                   ┌────────┼────────┐    ┌──────┼──────┐
                   ▼        ▼        ▼    ▼      ▼      ▼
              ┌────────┐┌────────┐┌──────────┐┌──────┐┌──────────┐
              │bundles  ││ items  ││attachments││returns││unlmtd_  │
              └──┬─────┘└──┬─────┘└──────────┘└──┬───┘│ swaps    │
                 │         │                      │    └──────────┘
                 ▼         │              ┌───────┘
              ┌────────┐   │              ▼
              │ items   │   │        ┌────────────┐
              │(bundle) │   │        │return_items │
              └─────────┘   │        └────────────┘
                            │
               ┌────────────┼─────────────────┐
               ▼            ▼                  ▼
         ┌──────────┐ ┌──────────┐     ┌───────────┐
         │ swaps    │ │penalties │     │  renewals  │
         │(swap_    │ └────┬─────┘     └─────┬─────┘
         │ pairs)   │      ▼                 ▼
         └──────────┘ ┌──────────────┐ ┌───────────────────┐
                      │penalty_waivers│ │renewal_transactions│
                      └──────────────┘ └───────────────────┘
```

### Furbooks Billing Domain

```
┌───────────────────┐       ┌──────────────────────┐
│ invoiceable_groups │◀──────│invoiceable_entity_    │
│                   │   1:N │genograms (tree)       │
│ ┌─addresses───┐   │       └──────────────────────┘
│ │delivery     │   │
│ │billing      │   │
│ │supplier     │   │
│ └─────────────┘   │
└────────┬──────────┘
         │
    ┌────┼──────────────────────┐
    ▼    ▼                      ▼
┌────────────────┐  ┌───────────────────────────┐
│invoice_schedules│  │revenue_recognition_schedules│
└───────┬────────┘  └────────────┬──────────────┘
        ▼                        ▼
┌────────────────┐  ┌───────────────────────┐
│ invoice_cycles  │  │ revenue_recognitions   │
│ (soft-deleted)  │  │ (soft-deleted)         │
└───────┬────────┘  └───────────────────────┘
        │
   ┌────┼────────┐
   ▼    ▼        ▼
┌──────┐┌────────────┐┌──────────────────────────┐
│invoices││outstandings││provisional_invoice_cycles │
└──┬───┘└─────┬──────┘└────────┬─────────────────┘
   │          ▼                ▼
   │   ┌─────────────────┐┌───────────────────────────────┐
   │   │outstanding_      ││provisional_invoice_cycle_waivers│
   │   │settlements       │└───────────────────────────────┘
   │   └─────────────────┘
   ▼
┌──────────────┐  ┌──────────────┐
│ credit_notes  │  │payment_receipts│
└──────────────┘  └──────────────┘
```

### Furbooks Double-Entry Accounting

```
┌──────────┐
│ ledgers   │──── 1 per customer per vertical
└────┬─────┘
     │
┌────┼────────────┐
▼                  ▼
┌──────────┐  ┌───────────────┐     ┌──────────┐
│ accounts  │  │journal_entries │◀────│ events    │
└──────────┘  └───────┬───────┘     │(from SMS) │
                      │             └──────────┘
                      ▼
              ┌────────────────────────────┐
              │journal_entry_transaction_   │
              │groups                       │
              └────────────┬───────────────┘
                           ▼
              ┌────────────────────────────┐
              │journal_entry_transactions   │
              │  type: DEBIT | CREDIT       │
              │  account_id → accounts      │
              └────────────────────────────┘

Refund flow:
┌──────────┐    ┌───────────────────┐    ┌────────────────┐
│ refunds   │───▶│refund_initiations  │───▶│refund_vouchers  │
└──────────┘    └───────────────────┘    └────────────────┘
```

---

## Cross-System Relationships

SMS and Furbooks are linked by **polymorphic references**, not foreign keys:

| Furbooks Column | Maps To | Description |
|-----------------|---------|-------------|
| `accountable_entity_id` + `accountable_entity_type` | SMS `items.id`, `bundles.id`, `plans.id`, `attachments.id` | The product being billed |
| `external_reference_id` + `external_reference_type` | SMS `orders.id`, `renewals.id`, `swaps.id` | The user action that triggered billing |
| `invoiceable_entity_id` + `invoiceable_entity_type` (genograms) | SMS product IDs | Tree mapping of SMS products |
| `customer_identifier` | Phone number | Cross-system customer key |
| `user_id` | External user service ID | |

**Data flow:** SMS emits Kafka events → Furbooks `events` table → triggers `journal_entries` + `invoice_schedules` + `revenue_recognition_schedules` creation.

---

## Key Enums Reference

| Enum | Values | Used In |
|------|--------|---------|
| **Vertical** | `FURNITURE`, `APPLIANCE` | All tables |
| **ItemState** | `CREATED`, `CONFIRMED`, `DISPATCHED`, `DELIVERED`, `ACTIVE`, `RENEWAL_OVERDUE`, `RETURNED`, `CANCELLED`, ... | items |
| **OrderState** | `CREATED`, `CONFIRMED`, `DISPATCHED`, `DELIVERED`, `ACTIVE`, `CANCELLED` | orders |
| **ReturnState** | `CREATED`, `CONFIRMED`, `DISPATCHED`, `COMPLETED`, `CANCELLED` | returns |
| **ReturnItemState** | `CREATED`, `CONFIRMED`, `DISPATCHED`, `PICKED_UP`, `CANCELLED` | return_items |
| **SwapState** | `CREATED`, `PAYMENT_PENDING`, `CONFIRMED`, `DISPATCHED`, `COMPLETED`, `CANCELLED` | swaps |
| **RenewalState** | `CREATED`, `APPLIED`, `CANCELLED` | renewals |
| **PenaltyState** | `CREATED`, `PAID`, `WAIVED`, `CANCELLED` | penalty |
| **InvoiceCycleState** | `CREATED`, `READY_TO_BE_INVOICED`, `INVOICED`, `CANCELLED` | invoice_cycles |
| **RevenueRecognitionState** | `FUTURE`, `PROCESSED`, `CANCELLED` | revenue_recognitions |
| **OutstandingState** | `TO_BE_SETTLED`, `SETTLED`, `WRITTEN_OFF` | outstandings |
| **AccountableEntityType** | `ITEM`, `BUNDLE`, `PLAN`, `ATTACHMENT` | Furbooks tables |
| **ExternalReferenceType** | `ORDER`, `RENEWAL`, `SWAP`, `RETURN`, ... | Furbooks tables |
| **RevenueRecognitionType** | `MONTHLY`, `ONESHOT` | invoice/revenue tables |
| **NormalBalance** | `DEBIT`, `CREDIT` | accounts |
| **JournalEntryTransactionType** | `DEBIT`, `CREDIT` | journal_entry_transactions |

---

## JSONB `monetary_components` Structure

Most Furbooks tables store pricing in a JSONB column called `monetary_components` (aliased as `mc` in queries):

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

**Extraction pattern:**
```sql
json_extract_path_text(mc, 'taxableAmount')::FLOAT    -- pre-tax rent
json_extract_path_text(mc, 'postTaxAmount')::FLOAT     -- with GST
json_extract_path_text(mc, 'tax', 'total')::FLOAT      -- total tax
```

> **⚠️ Tax rule:** CGST + SGST (intra-state) OR IGST (inter-state) — never sum all three.
