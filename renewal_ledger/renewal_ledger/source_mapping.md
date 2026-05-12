# Renewal Ledger — Column-to-Source Mapping

**Last updated:** 2026-03-09
**Status:** v2 — full rewrite complete. Core spine + user details + lifecycle dates + autopay + order context + return/pickup/TTO all resolved. Blocked columns explicitly flagged ❓.

---

## Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Confirmed mapping |
| ⚠️ | Preliminary — column/path needs schema validation before first run |
| ❓ | Unknown / TBD — blocked on Akshay clarification |

---

## Column Mapping

| `renewal_ledger` Column | Source DB | Source Table | Source Column / Expression | Notes | Status |
|---|---|---|---|---|---|
| `entity_type` | order_management_systems_evolve | `renewals` | `entity_type` | Confirmed from sample.sql | ✅ |
| `entity_id` | order_management_systems_evolve | `renewals` | `entity_id` | Confirmed from sample.sql | ✅ |
| `bundle_id` | order_management_systems_evolve | `items` | `bundle_id` | `it.bundle_id` via BUNDLE join; NULL for non-bundle | ✅ |
| `entity_name` | order_management_systems_evolve | `items` | `name` | `COALESCE(it.name, it_entity.name)` — BUNDLE or ITEM path | ✅ |
| `base_price` | order_management_systems_evolve | `items` | `pricing_details → basePrice` | `JSON_EXTRACT_PATH_TEXT(it_entity.pricing_details, 'basePrice')::NUMERIC(12,2)` — confirmed from rental_churn.sql | ✅ |
| `user_id` | order_management_systems_evolve | `renewal_transactions` | `user_id` | Confirmed from sample.sql | ✅ |
| `contact` | order_management_systems_evolve | `items` | `user_details → contactNo` | JSONB extraction: `JSON_EXTRACT_PATH_TEXT(user_details, 'contactNo')` | ✅ |
| `user_name` | order_management_systems_evolve | `items` | `user_details → name` | JSONB extraction: `JSON_EXTRACT_PATH_TEXT(user_details, 'name')` | ✅ |
| `email_id` | order_management_systems_evolve | `items` | `user_details → emailId` | JSONB extraction: `JSON_EXTRACT_PATH_TEXT(user_details, 'emailId')` | ✅ |
| `fur_id` | gringotts_evolve | `Payments` | `customer_identifier` | Confirmed from sample.sql | ✅ |
| `order_id` | order_management_systems_evolve | `items` | `order_id` | `it_entity.order_id` — items belong to orders | ✅ |
| `order_plan` | order_management_systems_evolve | `state_transitions` | `snapshot → tenureInMonths` | CTE: first ACTIVE/DELIVERED transition; ⚠️ state_transitions schema to verify | ⚠️ |
| `order_coupon` | order_management_systems_evolve | `orders` | `coupon_code` | ⚠️ Verify `coupon_code` column exists on orders table | ⚠️ |
| `order_date` | order_management_systems_evolve | `orders` | `created_at` | When order was placed (NOT activation date) | ✅ |
| `activation_date` | order_management_systems_evolve | `items` | `activation_date` | Delivery date = subscription start | ✅ |
| `order_type` | order_management_systems_evolve | `items`, `rent_to_purchase_items`, `swap_items`, `return_items` | Derived | CTE: TTO / Swap In / Swap Out / Return / New / Upsell; TTO logic confirmed from rental_churn.sql; ⚠️ swap_items.action enum values to verify | ⚠️ |
| `return_request_date` | order_management_systems_evolve | `returns` | `created_at` | Earliest return per item; `ret.created_at` NOT `requested_at` | ✅ |
| `pickup_date` | order_management_systems_evolve | `items` | `pickup_date` | Flat column on items — no extra join needed | ✅ |
| `revenue_loss_date` | order_management_systems_evolve | `items` | `charged_till_date + 1 day` | `DATEADD(day, 1, it_entity.charged_till_date)` | ✅ |
| `revenue_loss` | TBD | TBD | TBD | **TBD — formula not defined, ask Akshay** | ❓ |
| `return_type` | order_management_systems_evolve | `return_items`, `items` | Derived | CTE: FULL (all order items returned) vs PARTIAL | ✅ |
| `pickup_type` | order_management_systems_evolve | `items` | Derived | CTE: FULL (all order items have pickup_date) vs PARTIAL; NULL if no pickup | ✅ |
| `is_migrated_for_evolve` | order_management_systems_evolve | `items` | `is_migrated_for_evolve` | `COALESCE(it_entity.is_migrated_for_evolve, FALSE)` | ✅ |
| `is_autopay_enabled` | gringotts_evolve | `autopay_mandates` | `deactivated_at IS NULL` | TRUE when latest mandate exists and is not deactivated | ✅ |
| `autopay_activation_date` | gringotts_evolve | `autopay_mandates` | `created_at` | No `activated_at` column — creation date = activation | ✅ |
| `autopay_deactivation_date` | gringotts_evolve | `autopay_mandates` | `deactivated_at` | NULL if mandate still active | ✅ |
| `ufdiscount_config` | TBD | TBD | TBD | **TBD — JSON path not confirmed, ask Akshay** | ❓ |
| `ufdiscount_amt` | furbooks_evolve | `revenue_recognitions` | `monetary_components → discounts[0] → amount` | ⚠️ Assumes index 0 is UF discount — verify with Akshay | ⚠️ |
| `coupon` | furbooks_evolve | `revenue_recognitions` | `monetary_components → discounts[0] → code` | ⚠️ JSON path structure to verify | ⚠️ |
| `coupon_discount_amount` | furbooks_evolve | `revenue_recognitions` | `monetary_components → discounts[0] → amount` | ⚠️ JSON path structure to verify | ⚠️ |
| `renewal_discountfactor` | TBD | TBD | TBD | **TBD — source column not confirmed, ask Akshay** | ❓ |
| `coupon_amount_per_month` | Derived | — | `coupon_discount_amount / tenure_in_months` | `coupon_discount_amount / NULLIF(r.tenure_in_months, 0)` | ✅ |
| `payment_date` | gringotts_evolve | `Payments` | `created_at + INTERVAL '330 minutes'` | IST offset (+5:30); confirmed from sample.sql | ✅ |
| `charge_till_date` | order_management_systems_evolve | `items` | `charged_till_date` | Direct column on items; replaces wrong sms.subscriptions reference | ✅ |
| `applicable_on` | order_management_systems_evolve | `renewals` | `applicable_on` | Confirmed from sample.sql | ✅ |
| `brpu` | TBD | TBD | TBD | **TBD — source column not confirmed, ask Akshay** | ❓ |
| `arpu` | gringotts_evolve | `Payments` | `amount` | Confirmed from sample.sql | ✅ |
| `tto_amount` | order_management_systems_evolve | `rent_to_purchase_items` | `payment_details → payableAfterPaymentOffers.byCashPostTax` | Replaces wrong furbooks.tto_orders reference | ⚠️ |
| `tto_coupon` | TBD | TBD | TBD | **TBD — column not confirmed in rent_to_purchase_items, ask Akshay** | ❓ |
| `vas1` | order_management_systems_evolve | `Value_Added_Services` | `name` | Confirmed column name | ✅ |
| `vas1_amount` | order_management_systems_evolve | `Value_Added_Services` | `payment_details → payableAfterPaymentOffers.byCashPostTax` | JSON extraction confirmed from sample.sql | ✅ |
| `per_month_vas1` | order_management_systems_evolve | `Value_Added_Services` | Derived | `amount / (DATEDIFF(day, start_date, end_date) / 30.4)` | ✅ |
| `vas2` | order_management_systems_evolve | `Value_Added_Services` | `name` | Confirmed column name | ✅ |
| `vas2_amount` | order_management_systems_evolve | `Value_Added_Services` | `payment_details → payableAfterPaymentOffers.byCashPostTax` | JSON extraction confirmed from sample.sql | ✅ |
| `per_month_vas2` | order_management_systems_evolve | `Value_Added_Services` | Derived | `amount / (DATEDIFF(day, start_date, end_date) / 30.4)` | ✅ |
| `transaction_type` | — | — | Hardcoded `'Renewal'` | Constant in INSERT | ✅ |
| `transaction_id` | gringotts_evolve | `Payments` | `id` | `pay.id`; confirmed from sample.sql; deduplication key | ✅ |
| `transaction_type_detail` | order_management_systems_evolve | `renewals` | `type` | `r.type`; confirmed from sample.sql | ✅ |
| `acquisition_segment` | order_management_systems_evolve | `orders` | `segments_snapshot → segments[0]` | JSONB: `JSON_EXTRACT_PATH_TEXT(o.segments_snapshot, 'segments', '0')`; ⚠️ path to verify | ⚠️ |
| `segment_snapshot` | order_management_systems_evolve | `orders` | `segments_snapshot → segments[0]` | Same source as acquisition_segment; ⚠️ path to verify | ⚠️ |
| `vertical` | order_management_systems_evolve | `renewal_transactions` | `vertical` | `rt.vertical`; confirmed from sample.sql | ✅ |
| `updated_at` | — | — | `GETDATE()` | ETL load timestamp | ✅ |

---

## Source DB Summary

### gringotts_evolve (Payment system — confirmed)
Confirmed tables:
- `Payments` — `id`, `amount`, `status` (2 = successful), `created_at`, `customer_identifier`
- `autopay_mandates` — `id`, `user_id`, `customer_identifier`, `payment_id`, `status`, `created_at`, `deactivated_at`, `deactivated_by`, `deactivation_medium`, `updated_at`, `metadata`, `expiry`, `source`, `activation_medium`, `activation_medium_version`
  - **NO `activated_at` column**; **NO `order_id` column** — confirmed from autopay.sql

### order_management_systems_evolve (Subscription Management System — confirmed)
Confirmed tables:
- `renewal_transactions` — `id`, `payment_id`, `user_id`, `vertical`, `state`, `created_at`
- `renewals` — `id`, `renewal_transaction_id`, `entity_type`, `entity_id`, `type`, `applicable_on`, `applied_on`, `state`, `payment_details` (JSON), `tenure_in_months`
- `Value_Added_Services` — `id`, `state`, `entity_id`, `entity_type`, `user_action_id`, `user_action_type`, `payment_details` (JSON); filter: `state <> 'CANCELLED'`
- `items` — `id`, `name`, `order_id`, `bundle_id`, `user_id`, `user_details` (JSONB: name/emailId/contactNo), `vertical`, `state`, `activation_date`, `charged_till_date`, `tenure_in_months`, `pickup_date`, `is_migrated_for_evolve`, `is_autopay_enabled`
- `orders` — `id`, `user_id`, `display_id`, `created_at`, `state`, `autopay_details` (JSONB), `segments_snapshot` (JSONB), `payment_details` (JSONB)
- `returns` — `id`, `state`, `created_at`, `display_id`, `user_details` (JSONB)
- `return_items` — `return_id`, `item_id`, `state`
- `bundles` — `id`, `name`, `order_id`
- `composite_items` — `id`, `name`, `order_id`, `bundle_id`, `plan_id`, `user_id`
- `plans` — `id`, `user_id`, `display_id`, `state`, `charged_till_date`, `activation_date`, `tenure_in_months`
- `rent_to_purchase_items` — `item_id`, `payment_details` (JSONB) — source for `tto_amount`

Tables with ⚠️ column names to verify:
- `state_transitions` — `entity_id`, `entity_type`, `to_state`, `created_at`, `snapshot` (JSON containing `tenureInMonths`)
- `swap_items` — presumed columns: `swap_in_item_id`, `swap_out_item_id`

### furbooks_evolve (Revenue system — partially confirmed)
Confirmed tables:
- `revenue_recognitions` — `accountable_entity_id`, `accountable_entity_type`, `external_reference_id` (= renewals.id), `external_reference_type`, `monetary_components` (JSONB: discounts array with amount/catalogReferenceId/code), `start_date`, `end_date`, `state`; filter: `state NOT IN ('CANCELLED', 'INVALIDATED')`

Tables with ⚠️ column names to verify:
- `invoice_schedules` — `external_reference_id`, `external_reference_type`, `state`, `monetary_components_taxableAmount` ⚠️, `number_of_invoice_cycles` ⚠️

---

## Removed / Corrected References

| Old (incorrect) reference | Correct replacement | Reason |
|---|---|---|
| `sms.users u → u.mobile / u.full_name / u.email` | `items.user_details` JSONB | No flat users table; user details in JSONB |
| `furbooks.orders o ON o.id = pay.order_id` | `order_management_systems_evolve.orders o ON o.id = it_entity.order_id` | Orders live in SMS, not Furbooks; Payments has no order_id |
| `sms.subscriptions sub` | `items.charged_till_date`, `items.is_migrated_for_evolve` | No subscriptions table; columns are on items |
| `sms.billing_cycles bc` | Removed | Table does not exist |
| `sms.billing_line_items bli` | Removed | Table does not exist; coupons extracted from revenue_recognitions JSONB |
| `sms.discount_configs dc` | NULL — TODO | Table does not exist; ufdiscount_config source blocked |
| `sms.renewal_pricing rp` | NULL — TODO | Table does not exist; renewal_discountfactor source blocked |
| `sms.autopay_mandates am` | `gringotts_evolve.autopay_mandates am` | Autopay mandates live in gringotts, not SMS |
| `am.activated_at` | `am.created_at` | Column `activated_at` does not exist; creation = activation |
| `am.order_id = o.id` | `am.user_id = rt.user_id` | No `order_id` column on autopay_mandates |
| `sms.return_requests ret` | `order_management_systems_evolve.returns ret` | Correct table name; column `requested_at` → `created_at` |
| `sms.pickups pk` | `it_entity.pickup_date` (flat column) | No pickups table; pickup_date is on items directly |
| `furbooks.tto_orders tto` | `order_management_systems_evolve.rent_to_purchase_items rtp` | TTO lives in SMS, not Furbooks |
| `sms.user_segments seg` | `orders.segments_snapshot` JSONB | No user_segments table; segments in orders JSONB |

---

## Still Blocked (❓) — Ask Akshay Before Populating

| Column | Question |
|---|---|
| `revenue_loss` | Formula not defined |
| `brpu` | Source column not confirmed |
| `ufdiscount_config` | JSON path in monetary_components not confirmed |
| `renewal_discountfactor` | Source column not confirmed |
| `tto_coupon` | Column in rent_to_purchase_items not confirmed |

---

## Open ⚠️ Items — Verify Before First Run

| Item | Question |
|---|---|
| `base_price` | Verify `monetary_components_taxableAmount` and `number_of_invoice_cycles` column names in `furbooks_evolve.invoice_schedules` |
| `order_coupon` | Verify `coupon_code` column exists on `order_management_systems_evolve.orders` |
| `order_plan` | Verify `state_transitions` table schema (columns: entity_id, entity_type, to_state, created_at, snapshot JSON) |
| `order_type` | Verify `swap_items` table name and columns (`swap_in_item_id`, `swap_out_item_id`) |
| `coupon` / `coupon_discount_amount` / `ufdiscount_amt` | Verify `monetary_components` discounts JSON structure: `{ discounts: [{amount, catalogReferenceId, code}] }` |
| `acquisition_segment` / `segment_snapshot` | Verify `segments_snapshot` JSONB path: `{ segments: ["..."] }` — confirm index 0 is acquisition segment |
| `vas1` / `vas2` | Verify `vas_name` column name in `Value_Added_Services` |
| `per_month_vas1` / `per_month_vas2` | Verify `per_month_amount` column name in `Value_Added_Services` |
| `tto_amount` | Verify `rent_to_purchase_items` table structure and JSONB path |
