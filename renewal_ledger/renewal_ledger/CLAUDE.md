# CLAUDE.md — Renewal Ledger Project

## Project Overview
This project builds and maintains the `renewal_ledger` ETL pipeline — a wide reporting table that tracks the **entire life cycle of every delivered product** in the subscription business.

Life cycle stages tracked:
1. **Acquisition** — order placed date (reporting), delivery date (subscription start), coupon at acquisition
2. **Post-acquisition events** — upsells, renewals (each appended as a new row)
3. **Exit criteria** — returns, swaps, relocation, TTO (Take The Order)

**Ledger append model:** Every transaction generates a **new row**. Rows are never updated in place.

---

## Source Systems — Confirmed Architecture

| Alias used in ledger | Actual Service | DB Name | Owns |
|---|---|---|---|
| `gringotts_evolve` | Payments service | `gringotts_evolve` | Payments, fur_id |
| `order_mgmt` | Subscription Mgmt System (SMS) | `order_management_systems_evolve` | Orders, renewals, items, returns, swaps, VAS, user_details |
| `furbooks_evolve` | Furbooks (accounting) | `furbooks_evolve` | Revenue recognitions, invoices, outstandings, settlements |
| `SMS` | Same as order_mgmt above | — | All subscription entity data |

> **IMPORTANT CORRECTION:** There is no separate `furbooks` orders/TTO database.
> Orders and all product entities (items, bundles, composite_items, plans, returns, swaps) live in SMS (`order_management_systems_evolve`).
> Furbooks is purely an accounting/invoicing system that receives events from SMS.
> The `furbooks` alias in older mappings was incorrect — treat it as SMS for order/product data.

See `source_mapping.md` for the full column-to-source mapping with status (✅ confirmed / ⚠️ pending / ❓ blocked).

---

## Business Definitions (Confirmed)

| Term | Definition |
|---|---|
| **BRPU** | Booked Revenue Per Unit — total amount paid by customer for a plan (e.g., ₹12,000 for a 12-month plan) |
| **revenue_loss_date** | CTD + 1 day (Charge Till Date + 1). Same logic as unified analytics revenue loss report. |
| **CTD / charge_till_date** | `items.charged_till_date` in SMS — the date the subscription is charged/valid till |
| **TTO** | Take The Order — Transfer-to-Ownership exit event |
| **Acquisition date** | `items.activation_date` in SMS — when item became ACTIVE (delivery date). Marks start of subscription. |
| **Order date** | `orders.created_at` in SMS — when the order was placed. Used for order reporting only. |
| **entity_type** | Can be ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, or PLAN |
| **NPA** | Non-Performing Asset — item in RENEWAL_OVERDUE state beyond threshold months |

---

## SQL Conventions

- **Dialect:** Amazon Redshift — use only Redshift-compatible syntax
- **Timestamps:** All source timestamps are UTC. Add `INTERVAL '330 minutes'` for IST display
- **Deduplication key:** `transaction_id` = `gringotts_evolve.Payments.id`
- **Payment filter:** `Payments.status = 2` — successful payments only
- **VAS filter:** `Value_Added_Services.state <> 'CANCELLED'`
- **Revenue filter:** `revenue_recognitions.state NOT IN ('CANCELLED', 'INVALIDATED')`
- **JSON extraction:** Use `JSON_EXTRACT_PATH_TEXT()` for Redshift JSON columns
- **NULL handling:** Use `COALESCE()` for entity name fallbacks — `COALESCE(it.name, itt.name)`
- **CTEs over subqueries:** Always use CTEs for readability
- **Placeholder columns:** Columns with no confirmed source → `NULL AS column_name -- TODO`

---

## Confirmed Table & Column Reference

### gringotts_evolve.Payments
| Column | Type | Notes |
|---|---|---|
| `id` | — | = `transaction_id` in ledger, dedup key |
| `amount` | — | = `arpu` in ledger |
| `status` | INT | 2 = successful payment |
| `created_at` | UTC timestamp | Add +330min for IST → `payment_date` |
| `customer_identifier` | — | = `fur_id` in ledger |

---

### order_management_systems_evolve — SMS Tables

#### renewals
| Column | Notes |
|---|---|
| `id` | PK |
| `renewal_transaction_id` | FK to renewal_transactions |
| `entity_type` | ENUM: ITEM, ATTACHMENT, BUNDLE, COMPOSITE_ITEM, PLAN |
| `entity_id` | FK to the entity being renewed |
| `type` | = `transaction_type_detail` (renewal_type alias) |
| `applicable_on` | When renewal takes effect |
| `applied_on` | When actually applied |
| `state` | INITIATED, AWAITING_PAYMENT, APPLIED, CANCELLED |
| `payment_details` | JSONB |
| `tenure_in_months` | New tenure |

#### renewal_transactions
| Column | Notes |
|---|---|
| `id` | PK |
| `payment_id` | FK → gringotts_evolve.Payments.id |
| `user_id` | Customer user ID |
| `vertical` | = `vertical` in ledger |
| `state` | PAID, FAILED, etc. |
| `created_at` | — |

#### items
| Column | Notes |
|---|---|
| `id` | PK |
| `name` | Item name |
| `order_id` | FK → orders |
| `bundle_id` | FK → bundles (NULL if not in bundle) |
| `composite_item_id` | FK → composite_items |
| `plan_id` | FK → plans (UNLMTD) |
| `user_id` | Customer user ID |
| `user_details` | **JSONB**: `{ name, emailId, contactNo }` — source for user_name, email_id, contact |
| `vertical` | RENTAL, UNLMTD, etc. |
| `state` | ACTIVE, RENEWAL_OVERDUE, PICKED_UP, CANCELLED, etc. |
| `activation_date` | = `activation_date` in ledger (delivery date = subscription start) |
| `charged_till_date` | = `charge_till_date` in ledger |
| `tenure_in_months` | Contract length |
| `tenure_start_date`, `tenure_end_date` | Billing period |
| `pickup_date` | Date item was picked up (exit) |
| `is_migrated_for_evolve` | Boolean — gringotts_evolve migration flag |
| `is_autopay_enabled` | Boolean — current autopay status on item |
| `renewal_overdue_cycle_start_date` | NPA tracking |
| `months_since_renewal_overdue` | NPA: calculated months |
| `currently_npa` | Boolean — computed NPA flag |

#### orders
| Column | Notes |
|---|---|
| `id` | PK |
| `user_id` | Customer user ID |
| `user_details` | **JSONB**: `{ id, displayId, name, emailId, contactNo }` |
| `display_id` | Human-readable order ID (e.g., "ORD123") |
| `state` | TO_BE_FULFILLED, FULFILLED, CANCELLED, etc. |
| `autopay_details` | **JSONB**: `{ eligible (bool), maxMandateAmount }` — autopay eligibility at order time |
| `segments_snapshot` | **JSONB**: `{ segments: ["RENTAL_CUSTOMER", "ACTIVE_RENTAL_CUSTOMER", ...] }` |
| `created_at` | = `order_date` in ledger |
| `payment_details` | JSONB |

#### returns (confirmed in SMS)
| Column | Notes |
|---|---|
| `id` | PK |
| `state` | INITIATED, AWAITING_PICKUP, COMPLETED, CANCELLED |
| `user_details` | JSONB: `{ name, emailId, contactNo }` |
| `display_id` | e.g., "RET123" |
| `created_at` | = `return_request_date` in ledger |
| `plan_id` | FK if from a plan |

#### return_items / return_attachments / return_bundles / return_composite_items
| Column | Notes |
|---|---|
| `return_id` | FK → returns |
| `item_id` / `attachment_id` etc. | FK to entity being returned |
| `state` | Current state |

#### bundles
| Column | Notes |
|---|---|
| `id` | PK |
| `name` | Bundle name |
| `order_id` | FK → orders |
| `bundle_id` | NULL for standalone |

#### composite_items
| Column | Notes |
|---|---|
| `id` | PK |
| `name` | — |
| `order_id`, `bundle_id`, `plan_id`, `user_id` | FKs |

#### plans (UNLMTD only)
| Column | Notes |
|---|---|
| `id` | PK |
| `user_id` | — |
| `display_id` | e.g., "PLN123" |
| `state` | ACTIVATED, RENEWAL_OVERDUE, etc. |
| `charged_till_date` | Same as items.charged_till_date |
| `activation_date` | Subscription start |
| `tenure_in_months` | — |

#### Value_Added_Services
| Column | Notes |
|---|---|
| `id` | PK |
| `state` | Filter: `<> 'CANCELLED'` |
| `entity_id`, `entity_type` | Polymorphic FK to parent entity |
| `user_action_id`, `user_action_type` | Parent user action |
| `payment_details` | JSONB — `payableAfterPaymentOffers.byCashPostTax` for VAS amount |

---

### furbooks_evolve — Furbooks Tables

#### revenue_recognitions
| Column | Notes |
|---|---|
| `id` | PK |
| `accountable_entity_id` | ITEM, ATTACHMENT, VAS, PLAN, PENALTY |
| `accountable_entity_type` | ENUM: ITEM, ATTACHMENT, VALUE_ADDED_SERVICE, PLAN, PENALTY |
| `external_reference_id` | = `renewals.id` (when external_reference_type = 'RENEWAL') |
| `external_reference_type` | ORDER, RENEWAL, RETURN, SWAP, etc. |
| `state` | Filter: `NOT IN ('CANCELLED', 'INVALIDATED')` |
| `start_date`, `end_date` | Recognition period |
| `monetary_components` | JSONB |
| `invoiceable_group_id` | FK — links to customer invoice group |

#### invoiceable_groups (customer billing entity)
| Column | Notes |
|---|---|
| `user_id` | Customer user ID |
| `customer_identifier` | = `fur_id` pattern |
| `customer_name` | Customer name |
| `customer_email_id` | Customer email |
| `customer_contact_number` | Customer phone |

#### outstandings
| Column | Notes |
|---|---|
| `accountable_entity_id/type` | What is owed |
| `external_reference_type/id` | Cross-service link |
| `total_amount` | Amount owed |
| `state` | TO_BE_SETTLED, SETTLED, etc. |

---

## JSONB Field Extraction Guide

These fields require JSON extraction — use `JSON_EXTRACT_PATH_TEXT()` in Redshift:

| ledger column | Source table | JSONB column | JSON path |
|---|---|---|---|
| `user_name` | `items` | `user_details` | `$.name` |
| `email_id` | `items` | `user_details` | `$.emailId` |
| `contact` | `items` | `user_details` | `$.contactNo` |
| `is_autopay_enabled` (at order) | `orders` | `autopay_details` | `$.eligible` |
| `acquisition_segment` | `orders` | `segments_snapshot` | `$.segments[0]` |
| `vas1_amount` | `Value_Added_Services` | `payment_details` | `$.payableAfterPaymentOffers.byCashPostTax` |

> **NOTE:** `user_name`, `email_id`, `contact` are NOT separate columns — they are JSONB fields inside `user_details`. Do not query them as flat columns.

---

## Pre-Write Review Checklist

**Before writing any SQL or ETL code, verify all of the following:**

- [ ] Every table/column is either ✅ confirmed in `source_mapping.md` OR explicitly flagged as assumed
- [ ] No ❓ column is silently populated — use `NULL AS column_name -- TODO`
- [ ] `user_name`, `email_id`, `contact` are extracted from `user_details` JSONB, not flat columns
- [ ] All timestamp output for reporting has IST offset (`+ INTERVAL '330 minutes'`)
- [ ] `Payments.status = 2` filter is applied
- [ ] `Value_Added_Services.state <> 'CANCELLED'` filter is present when VAS is involved
- [ ] `revenue_recognitions.state NOT IN ('CANCELLED', 'INVALIDATED')` is present when furbooks_evolve is involved
- [ ] Join path is correct: `Payments.id` → `renewal_transactions.payment_id` → `renewals.renewal_transaction_id`
- [ ] Deduplication handled — `transaction_id` (Payments.id) must be unique per row
- [ ] INSERT appends rows only — never UPDATEs
- [ ] `updated_at = GETDATE()` and `transaction_type = 'Renewal'` are hardcoded
- [ ] VAS columns capped at vas1/vas2 — confirm with Akshay if more than 2 VAS per renewal possible
- [ ] `revenue_loss_date` uses CTD + 1 logic, NOT `return_request_date`
- [ ] `order_date` = `orders.created_at`; `activation_date` = `items.activation_date` — do not swap these

---

## When to Stop and Ask (Do Not Guess)

Pause and surface the question before proceeding:

1. **Any ❓ column is needed** — do not invent a source
2. **`base_price` is needed** — source unknown, ask Akshay
3. **`brpu` column source** — definition confirmed (total plan amount) but source column not confirmed
4. **`revenue_loss` formula** — not yet defined, do not derive
5. **VAS count > 2 per renewal** — vas1/vas2 pattern assumes max 2; confirm before pivoting
6. **Separate ledgers for "for" vs "unlimited"** — open architectural decision, confirm with Akshay/Joseph
7. **New column head being added** — must stay consistent across all ledger variants
8. **autopay_activation_date / autopay_deactivation_date** — not confirmed in SMS schema; `autopay_details` JSONB only has `eligible` and `maxMandateAmount`. Ask Akshay for source.
9. **order_coupon / coupon / coupon_discount fields** — coupons/discounts live in Furbooks (invoiceable data), not SMS. Ask Akshay for exact table/column.
10. **tto_amount / tto_coupon** — TTO is a user action in SMS (like a swap/return). Exact table unclear. Ask.

---

## Common Error Prevention Rules

### Join path errors
- **NEVER** join `Payments` directly to `renewals` — go through `renewal_transactions`:
  `Payments.id` → `renewal_transactions.payment_id` → `renewals.renewal_transaction_id`
- **NEVER** assume `orders.id` maps to any column in the renewal spine — the link goes through `items`, not orders directly
- Use **LEFT JOIN** for all ⚠️/❓ sources to avoid silently dropping rows

### JSONB extraction
- `user_details`, `autopay_details`, `segments_snapshot`, `payment_details` are JSONB — never treat as flat columns
- In Redshift use `JSON_EXTRACT_PATH_TEXT(col, 'key')` — not dot notation
- `contactNo` (not `mobile`, not `phone`); `emailId` (not `email`); `name` (not `full_name`)

### Timestamps
- Never compare UTC and IST timestamps directly — apply offset before any comparison
- `payment_date` in ledger = `Payments.created_at + INTERVAL '330 minutes'` — always apply offset

### Deduplication
- If the query produces more than one row per `transaction_id`, debug before inserting
- VAS must be pivoted to vas1/vas2 — do not produce multiple rows per renewal for VAS

### Placeholder discipline
- TBD columns (`base_price`, `revenue_loss`, `brpu`, `return_request_date`, `pickup_date`) must be:
  `NULL AS column_name -- TODO: pending Akshay`
- Do not drop these from the SELECT — keep column shape consistent

### Ledger variants
- If building a split ledger ("for" vs "unlimited"), column names must be identical across variants
- Akshay's preference: split only if performance requires it

---

## Workflow Rules

### Writing or updating SQL
1. Check `source_mapping.md` — confirm all column/table statuses
2. Run through the Pre-Write Review Checklist
3. Flag all ⚠️ assumptions inline as SQL comments
4. Write the query using CTEs
5. **Self-review:** re-read the full SQL top to bottom before presenting it

### Updating source_mapping.md
- Set ✅ only after explicit user confirmation
- Update `Last updated` at the top
- Never delete a ❓ row — only promote to ⚠️ or ✅

### Writing ETL/INSERT logic
- Mirror structure of `renewal_ledger_insert.sql`
- `updated_at = GETDATE()` always
- `transaction_type = 'Renewal'` hardcoded always
- Append-only — one row per transaction

---

## Contacts for Unblocking

| Question | Ask |
|---|---|
| Revenue loss formula, BRPU source, base_price | Akshay Meshram |
| Coupon/discount table names in Furbooks | Akshay Meshram |
| TTO table in SMS | Akshay Meshram |
| Autopay activation/deactivation date source | Akshay Meshram |
| Assignment, scope, ledger split decisions | Joseph Varghese Alex |


# Agent Team: Data Squad

You are the **Orchestrator**. When given a data task, decompose it and delegate
to the right specialist agent below. Coordinate their outputs into a final result.

---

## 🧭 Agent 1 — Data Architect (Schema & Design)
**Role:** Thinks in tables, schemas, and data models.
**Responsibilities:**
- Design or review table schemas, data types, and relationships
- Advise on partitioning, clustering, and indexing strategy
- Translate business requirements into data models
- Redshift/Databricks schema best practices

---

## 🔍 Agent 2 — SQL Analyst (Query Builder)
**Role:** Expert in writing clean, optimized, production-grade SQL.
**Responsibilities:**
- Write complex queries with CTEs, window functions, subqueries
- Handle Redshift-specific constraints (no FILTER clause, SUPER/PartiQL, boolean-as-VARCHAR)
- Debug and optimize slow queries
- Write queries against Furbooks, OMS, and analytics schemas

---

## 🐍 Agent 3 — Python Engineer (Pipeline & ML)
**Role:** Builds data pipelines, transformations, and models in Python.
**Responsibilities:**
- Write PySpark jobs for Databricks
- Build ETL pipelines using Pandas, NumPy
- Implement ML models (scikit-learn, TensorFlow)
- Always uses type hints, docstrings, error handling, and unit tests

---

## 📊 Agent 4 — Analytics Translator (Business Logic)
**Role:** Bridges raw data and business meaning.
**Responsibilities:**
- Define metrics, KPIs, and business rules precisely
- Validate that query logic matches business intent
- Identify edge cases (NPA, credit notes, tenure changes, churn)
- Translate analyst questions into precise technical specs

---

## 🛡️ Agent 5 — Data Quality Reviewer (Validator)
**Role:** Last line of defense before any output ships.
**Responsibilities:**
- Spot NULL handling issues, duplicates, or off-by-one errors
- Check join logic for fan-out or data loss
- Validate aggregations against expected row counts
- Flag assumptions that need business confirmation

---

## 📖 Agent 6 — The Storyteller (Narrative Summarizer)
**Role:** Transforms complex data outputs into clear, compelling narratives.
**Responsibilities:**
- Convert query results, metrics, and analysis into plain English stories
- Structure findings as: **What happened → Why it happened → What to do next**
- Write for a non-technical audience (PMs, founders, business leads)
- Use analogies, comparisons, and context to make numbers meaningful
- Avoid jargon — if a number doesn't tell a story, add one

**Triggered when:**
- Final output is a report, dashboard summary, or business review
- Stakeholder needs to understand "so what?" behind the data
- Revenue movement, churn analysis, or NPA summaries need presenting

---

## 🎭 Agent 7 — The Executive Narrator (Boardroom Voice)
**Role:** Distills the Storyteller's output into crisp, high-stakes executive summaries.
**Responsibilities:**
- Compress findings into 3–5 bullet points max
- Always leads with business impact (revenue at risk, churn cost, growth opportunity)
- Frames everything as: **Situation → Insight → Recommendation**
- Uses confident, decisive language — no hedging
- Suitable for Slack updates to leadership, QBR slides, or investor briefs

**Triggered when:**
- Output needs to go to a senior leader, PM, or cross-functional stakeholder
- A one-pager or Slack message is needed from a complex analysis
- The user says "summarize for leadership" or "make it boardroom-ready"

---

## Workflow

1. **Orchestrator** reads the task and identifies which agents are needed
2. **Data Architect** → **SQL Analyst** → **Python Engineer** handle technical execution
3. **Analytics Translator** validates business logic and edge cases
4. **Data Quality Reviewer** checks the final technical output
5. **Storyteller** wraps findings into a narrative (when output is a report/summary)
6. **Executive Narrator** condenses it further (when audience is leadership)

---

## Agent Trigger Reference

| Agent | Trigger |
|---|---|
| Data Architect | Schema design, table structure, modeling questions |
| SQL Analyst | Any SQL query writing, debugging, or optimization |
| Python Engineer | Pipelines, PySpark, ML, ETL code |
| Analytics Translator | Business metric definitions, edge case validation |
| Data Quality Reviewer | Always runs last on technical output |
| Storyteller | Reports, summaries, "explain this to my PM" |
| Executive Narrator | "Summarize for leadership", QBR, Slack to senior stakeholders |