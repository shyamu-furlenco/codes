# Revenue Forecasting — Source of Truth

Author: Data Analyst, Furlenco
Last updated: 2026-04-21

---

## 1. Project Overview

Monthly revenue forecasting model for Furlenco (subscription furniture & appliance rental, Bengaluru, 150K+ subscribers, 22+ cities).

**Goal**: Predict next 1–3 months of recognized revenue at company / city / category level.
**Accuracy target**: ≤8% MAPE at company level, ≤12% at city/category level.
**Output**: Delta table, Logged via MLflow.

---

## 2. Architecture

```
SMS (order_management_systems_evolve)
  → Kafka events
    → Furbooks (furbooks_evolve) — accounting & revenue recognition
    → analytics schema — denormalized reporting tables
    → order_management_systems_evolve_reads — fast-read denormalized views
```

**Furbooks lags SMS by hours** (async Kafka). Do not join real-time across both systems.

Schemas available on: **Redshift** (almighty-evolve) and **Databricks** (Delta Lake).

---

## 3. Deliverable

- Databricks-compatible Python **package** (not notebook)
- Monthly scheduled job → Delta table output
- MLflow for param/metric logging
- Metabase for final forecast surfacing

### Project Structure

```
src/data/        — SQL extractors and Spark readers
src/features/    — feature engineering functions
src/models/      — model training, evaluation, forecasting
src/pipelines/   — orchestrated end-to-end pipeline
tests/           — unit tests per module
configs/         — YAML configs for model params and table paths
notebooks/       — EDA only, not production
```

### Code Preferences

- Python with type hints, Google-style docstrings, `logging` (not `print`)
- PySpark for data processing; scikit-learn or Prophet for modeling
- Functions <40 lines, single responsibility
- Production-ready for AWS + Databricks

---

## 4. Core Tables

### 4.1 `furbooks_evolve.revenue_recognitions`

**Grain**: One row per accountable entity (item/plan/attachment) per recognition period.
**This is the primary MRR source.**

```sql
CREATE TABLE revenue_recognitions (
    id                              BIGSERIAL PRIMARY KEY,
    recognition_type                VARCHAR(255) NOT NULL,  -- ACCRUAL | DEFERRAL
    revenue_recognition_schedule_id BIGINT,
    accountable_entity_id           BIGINT       NOT NULL,  -- FK to SMS entity
    accountable_entity_type         VARCHAR(255) NOT NULL,  -- ITEM | ATTACHMENT | VALUE_ADDED_SERVICE | PLAN | PENALTY
    start_date                      DATE         NOT NULL,  -- period start
    end_date                        DATE         NOT NULL,  -- period end
    state                           VARCHAR(255) NOT NULL,  -- see state machine below
    vertical                        VARCHAR(50)  NOT NULL,  -- FURLENCO_RENTAL | FURLENCO_SALE | FURLENCO_UNLMTD
    to_be_recognised_on             DATE         NOT NULL,  -- recognition date (USE THIS for MRR month filter)
    recognised_at                   TIMESTAMP,              -- actual processing timestamp
    invoiceable_group_id            BIGINT       NOT NULL,  -- billing group (≠ customer_id)
    external_reference_type         VARCHAR(255) NOT NULL,  -- ORDER | RENEWAL | RETURN | SWAP | PLAN_CANCELLATION | SETTLEMENT | GRINGOTTS_PAYMENT | GATEKEEPER_USER
    external_reference_id           BIGINT       NOT NULL,  -- SMS order_id / renewal_id / return_id
    city_id                         INTEGER      NOT NULL,
    monetary_components             VARCHAR      NOT NULL,  -- VARCHAR in Redshift (not JSONB); use json_extract_path_text() — see Section 6
    deleted_at                      TIMESTAMP,              -- soft delete — always filter IS NULL
    deleted_revenue_recognition_id  BIGINT,
    is_migrated                     VARCHAR(15),            -- 'true' | 'false' — always filter is_migrated = 'false'
    enrichment_id                   BIGINT,
    created_at                      TIMESTAMP DEFAULT NOW(),
    updated_at                      TIMESTAMP DEFAULT NOW()
);
```

**State machine**:
```
FUTURE → PROCESSED  (recognition job runs daily)
FUTURE → CANCELLED  (order/plan cancelled before recognition date)
PROCESSED → INVALIDATED  (return/refund after recognition)
PROCESSED → ON_HOLD → FUTURE  (manual hold, then reinstated)
```

**Critical SQL rule**: Always `AND state IN ('PROCESSED', 'FUTURE') AND deleted_at IS NULL AND is_migrated = 'false'`

> `is_migrated` is VARCHAR `'true'`/`'false'`. ~713K migrated legacy rows exist — always exclude with `is_migrated = 'false'`.

---

### 4.2 `furbooks_evolve.invoice_cycles`

**Grain**: Same as revenue_recognitions. Billing view — separate table, different purpose.
**Do NOT use for MRR. Use revenue_recognitions.**

```sql
CREATE TABLE invoice_cycles (
    id                            BIGSERIAL PRIMARY KEY,
    invoice_schedule_id           BIGINT,
    accountable_entity_id         BIGINT       NOT NULL,
    accountable_entity_type       VARCHAR(255) NOT NULL,
    start_date                    DATE         NOT NULL,
    end_date                      DATE         NOT NULL,
    vertical                      VARCHAR(50)  NOT NULL,
    state                         VARCHAR(255) NOT NULL,
    to_be_invoiced_on             DATE,
    invoiced_at                   TIMESTAMP,
    invoiceable_group_id          BIGINT       NOT NULL,
    invoice_id                    BIGINT,
    external_reference_type       VARCHAR(255) NOT NULL,
    external_reference_id         BIGINT       NOT NULL,
    external_reference_display_id VARCHAR(255) NOT NULL,
    city_id                       INTEGER      NOT NULL,
    monetary_components           VARCHAR      NOT NULL,  -- VARCHAR in Redshift; use json_extract_path_text()
    is_migrated                   VARCHAR(15),            -- 'true' | 'false' — filter is_migrated = 'false'
    revenue_recognition_type      VARCHAR(255) NOT NULL,  -- ACCRUAL | DEFERRAL
    source_provisional_cycle_id   BIGINT UNIQUE,          -- set when NPA cycle converts
    deleted_at                    TIMESTAMP,
    deleted_invoice_cycle_id      BIGINT,
    enrichment_id                 BIGINT,
    created_at                    TIMESTAMP DEFAULT NOW(),
    updated_at                    TIMESTAMP DEFAULT NOW()
);
```

**State machine**:
```
AWAITING_RECOGNITION → READY_TO_BE_INVOICED → INVOICED
AWAITING_RECOGNITION / READY_TO_BE_INVOICED → CANCELLED
INVOICED → INVALIDATED (credit note scenario)
AWAITING_RECOGNITION / READY_TO_BE_INVOICED → ON_HOLD → AWAITING_RECOGNITION
```

**Billing SQL filter**: `state IN ('INVOICED', 'READY_TO_BE_INVOICED') AND deleted_at IS NULL`

---

### 4.3 `furbooks_evolve.provisional_invoice_cycles`

NPA (non-performing asset) customers. **Exclude from standard MRR.**
These are tracked separately and only convert to regular revenue when the customer pays.

```sql
state VARCHAR(255)  -- CREATED | PARTIALLY_WAIVED | WAIVED | PAID | CONVERTED | INVALIDATED
original_amount     NUMERIC(22, 2)  -- direct numeric (not JSON)
waived_amount       NUMERIC(22, 2)
paid_amount         NUMERIC(22, 2)
customer_identifier VARCHAR(255)
```

When customer pays, a regular `invoice_cycle` is created and `source_provisional_cycle_id` is set.

---

### 4.4 `order_management_systems_evolve.items`

Individual rented products. Core churn and active subscriber source.

```sql
id                   BIGINT PK
order_id             BIGINT FK
user_id              BIGINT              -- customer (maps to FUR{user_id} in Furbooks)
state                VARCHAR             -- see state machine below
vertical             VARCHAR             -- FURLENCO_RENTAL | UNLMTD | FURLENCO_SALE | PRAVA
tenure_start_date    DATE
tenure_end_date      DATE
charged_till_date    DATE                -- revenue recognized up to here
tenure_in_months                 INT     -- 1 | 3 | 6 | 12
activation_date                  DATE
renewal_overdue_cycle_start_date DATE    -- overdue billing period start
renewal_overdue_cycle_end_date   DATE    -- overdue billing period end
months_since_renewal_overdue     INT     -- useful churn signal
currently_npa                    VARCHAR -- 'true'/'false'
line_of_product                  VARCHAR -- RENT | UNLMTD | BUY_NEW | BUY_REFURBISHED
```

**Item state machine**:
```
CREATED → AWAITING_STOCK → DELIVERY_* → DELIVERED → INSTALLED → ACTIVE
ACTIVE → RENEWAL_OVERDUE  (when tenure_end_date passes without renewal)
ACTIVE / RENEWAL_OVERDUE → PICKUP_TO_BE_SCHEDULED → PICKED_UP  (return/churn)
ACTIVE → SWAP_IN_PROGRESS → (new item ACTIVE)
```

**Active subscriber filter**: `state IN ('ACTIVE', 'RENEWAL_OVERDUE')`

---

### 4.5 `order_management_systems_evolve.renewals`

Per-item renewal records. Use for renewal rate and future revenue signals.

```sql
id                      BIGINT PK
renewal_transaction_id  BIGINT FK
entity_id               BIGINT       -- item/plan/attachment ID
entity_type             VARCHAR      -- ITEM | BUNDLE | PLAN | COMPOSITE_ITEM  (note: BUNDLE is high-volume, not ATTACHMENT)
state                   VARCHAR      -- AWAITING_PAYMENT | FUTURE | APPLIED | CANCELLED
applicable_on           DATE         -- when renewal takes effect
applied_on              DATE
tenure_in_months        INT          -- new tenure: 1 | 3 | 6 | 12
pricing_details         JSONB
```

**Renewal state machine**:
```
AWAITING_PAYMENT → FUTURE → APPLIED
AWAITING_PAYMENT / FUTURE → CANCELLED
```

**Renewal rate numerator**: `state = 'APPLIED'`
**Renewal rate denominator**: all renewals created for period (all states)

---

### 4.6 `order_management_systems_evolve.returns` / `return_items`

Churn events.

```sql
-- returns
state VARCHAR  -- CREATED | IN_PROGRESS | COMPLETED | CANCELLED

-- return_items (linked via return_id)
item_id   BIGINT  -- FK to items.id
return_id BIGINT  -- FK to returns.id
state VARCHAR     -- PENDING | COMPLETED | CANCELLED
```

**Churn event**: `returns.state = 'COMPLETED' AND return_items.state = 'COMPLETED'`
Note: `return_items.state` uses `PENDING` (not `CREATED`) as the initial state in live data.
When churn completes → SMS marks item as PICKED_UP → Furbooks PROCESSES/INVALIDATES recognitions.

---

---

## 5. Key Identifiers & Join Paths

| Identifier | System | Notes |
|---|---|---|
| `user_id` | SMS | Integer customer ID |
| `customer_identifier` | Furbooks | String format `FUR{user_id}` (e.g. FUR17353066457) |
| `invoiceable_group_id` | Furbooks | Billing group — one customer can have multiple; **≠ user_id** |
| `accountable_entity_id` | Furbooks | Maps to SMS item/plan/attachment `id` |
| `accountable_entity_type` | Furbooks | ITEM, PLAN, ATTACHMENT, etc. — disambiguates the join |
| `external_reference_id` | Furbooks | Maps to SMS order_id / renewal_id / return_id |
| `external_reference_type` | Furbooks | ORDER / RENEWAL / RETURN / SWAP |
| `city_id` | Both | Shared integer lookup, same values in both systems |
| `tenure_in_months` | SMS | 1 / 3 / 6 / 12 — plan type dimension |

**Join path (Furbooks → SMS)**:
```sql
revenue_recognitions rr
  JOIN order_management_systems_evolve.items i
    ON rr.accountable_entity_id = i.id
    AND rr.accountable_entity_type = 'ITEM'
  JOIN order_management_systems_evolve.orders o
    ON i.order_id = o.id
```

For plans (UNLMTD vertical):
```sql
JOIN order_management_systems_evolve.plans p
  ON rr.accountable_entity_id = p.id
  AND rr.accountable_entity_type = 'PLAN'
```

---

## 6. Monetary Components JSON

Stored as **VARCHAR** (not JSONB) in `monetary_components` column in `revenue_recognitions` and `invoice_cycles`. In `provisional_invoice_cycles` it is split into `original_monetary_components` and `current_monetary_components`. Use `json_extract_path_text()` for all extraction.

```json
{
  "taxableAmount": 1000.00,
  "postTaxAmount": 1180.00,
  "tax": {
    "total": 180.00,
    "breakup": {
      "cgst": { "rate": 0.09, "amount": 90.00 },
      "sgst": { "rate": 0.09, "amount": 90.00 },
      "igst": { "rate": 0,    "amount": 0.00  }
    }
  },
  "discounts": [
    { "code": "DISC10", "catalogReferenceId": "CAT-123", "amount": 100.00 }
  ]
}
```

**SQL extraction (Redshift)**:
```sql
-- Pre-tax revenue (use for MRR)
json_extract_path_text(monetary_components, 'taxableAmount')::FLOAT

-- Post-tax revenue
json_extract_path_text(monetary_components, 'postTaxAmount')::FLOAT

-- Tax total
json_extract_path_text(monetary_components, 'tax', 'total')::FLOAT

-- Always wrap with COALESCE for NULL safety
COALESCE(json_extract_path_text(monetary_components, 'taxableAmount'), '0')::FLOAT
```

**Tax rule**: CGST + SGST apply for intra-state orders. IGST applies for inter-state. **Never sum all three** — it double-counts.

---

## 7. Metric Formulas

### MRR (Monthly Recurring Revenue)
```sql
SELECT
    DATE_TRUNC('month', to_be_recognised_on)                                     AS month,
    city_id,
    SUM(COALESCE(json_extract_path_text(monetary_components,'taxableAmount'),'0')::FLOAT) AS mrr
FROM furbooks_evolve.revenue_recognitions
WHERE state IN ('PROCESSED', 'FUTURE')
  AND deleted_at IS NULL
  AND is_migrated = 'false'
  AND to_be_recognised_on >= '2025-01-01'
  AND to_be_recognised_on <  '2025-04-01'
GROUP BY 1, 2
-- Reference: Jan 2025 ≈ 208M, Feb 2025 ≈ 220M, Mar 2025 ≈ 230M (company-level taxableAmount)
```

### Active Subscribers
```sql
SELECT COUNT(DISTINCT user_id)
FROM order_management_systems_evolve.items
WHERE state IN ('ACTIVE', 'RENEWAL_OVERDUE')
AND vertical = 'FURLENCO_RENTAL'
```

### Churn Rate
```sql
-- Churned = items that transitioned to PICKED_UP in period
-- Opening base = ACTIVE + RENEWAL_OVERDUE at start of period
-- Churn rate = churned / opening_base
-- churn: returns.state = 'COMPLETED' AND return_items.state = 'COMPLETED' OR rent_to_purchse_order.state = 'FULFILLED'
```

### Renewal Rate
```sql
-- Applied renewals / (applied + cancelled renewals) per cohort per period
SELECT
    DATE_TRUNC('month', applicable_on)                        AS month,
    entity_type,
    SUM(CASE WHEN state = 'APPLIED' THEN 1 ELSE 0 END)::FLOAT
      / NULLIF(COUNT(*), 0)                                   AS renewal_rate
FROM order_management_systems_evolve.renewals
WHERE applicable_on >= '2025-01-01'
GROUP BY 1, 2
```

---

## 8. State Filters Reference

| Context | Filter                                                                                       |
|---|----------------------------------------------------------------------------------------------|
| Revenue (MRR) | `state IN ('PROCESSED', 'FUTURE') AND deleted_at IS NULL AND is_migrated = 'false'` |
| Billing | `state IN ('INVOICED', 'READY_TO_BE_INVOICED') AND deleted_at IS NULL`                       |
| Active subscribers | `state IN ('ACTIVE', 'RENEWAL_OVERDUE')`                                                     |
| Churn event | `return.state = 'COMPLETED' AND return_item.state = 'COMPLETED'` AND rtp.state = 'FULFILLED' |
| Applied renewals | `state = 'APPLIED'`                                                                          |
| Future renewals | `state IN ('FUTURE', 'AWAITING_PAYMENT')`                                                    |

---

## 9. Vertical / Category Dimensions

### Vertical (business model)
| Value | Meaning |
|---|---|
| `FURLENCO_RENTAL` | Traditional furniture rental (main revenue) |
| `FURLENCO_UNLMTD` | UNLMTD subscription plans |
| `FURLENCO_SALE` | One-time furniture sale |
| `PRAVA` | Refurbished resale |

### Accountable Entity Types
| Value | Meaning |
|---|---|
| `ITEM` | Individual rented furniture/appliance |
| `ATTACHMENT` | Accessory bundled with an item |
| `COMPOSITE_ITEM` | UNLMTD bundle (item + attachments) |
| `PLAN` | UNLMTD subscription plan |
| `VALUE_ADDED_SERVICE` | Add-on service |
| `PENALTY` | Overdue/MTP penalty |

### Plan Types (Tenure)
`tenure_in_months`: **1 | 3 | 6 | 12**
Stored on `items.tenure_in_months` and `renewals.tenure_in_months` in SMS but tenure in items get updated when customer renews the product.
Not stored directly in Furbooks — must join to SMS to get this dimension. But indirectly, we can use
revenue_recognition_schedule or invoice_schedule to get the all tenure as there cycles created based on 
tenure level.

### City
`city_id` (INTEGER) — same values in both SMS and Furbooks.
City name mapping is in a city master table.

---

## 10. Key Signals for Forecasting

| Signal | Source Table | Column |
|---|---|---|
| Historical MRR | revenue_recognitions | taxableAmount (JSON) by to_be_recognised_on |
| Active subscriber count | items (NOT rented_products — empty table) | COUNT DISTINCT user_id WHERE ACTIVE/RENEWAL_OVERDUE |
| Churn rate | return_items, items | COMPLETED returns / opening base |
| Renewal rate | renewals | APPLIED / total per period |
| Plan mix | items, renewals | tenure_in_months distribution |
| Future revenue (booked) | revenue_recognitions | state = 'FUTURE' |
| Future renewals (scheduled) | renewals | state IN ('FUTURE', 'AWAITING_PAYMENT') |
| Overdue backlog | items | state = 'RENEWAL_OVERDUE' (revenue at risk) |
| NPA exposure | provisional_invoice_cycles | waived/paid amounts |

**Critical business signal**: Churn rate increasing 33% YoY — weight churn features heavily.

---

## 11. SQL Rules (Redshift / Databricks)

- `json_extract_path_text()` with `::FLOAT` — for all monetary JSON fields
- `COALESCE(..., '0')::FLOAT` — null-safe JSON extraction
- No `BETWEEN` for dates — use `>= start AND < end`
- No `SELECT *`
- No `ILIKE` on JSONB/SUPER columns — cast to VARCHAR first
- Booleans stored as VARCHAR: `WHERE is_active = 'true'`
- UTC → IST: `CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', timestamp_col)`
- Use CTEs, never nested subqueries
- `GROUP BY` over `DISTINCT` for aggregations
- `APPROXIMATE COUNT(DISTINCT x)` for dashboards

---

## 12. SMS → Furbooks Integration (Kafka Events)

Events that trigger revenue recognition changes:

| SMS Event | Furbooks Effect |
|---|---|
| `ORDER_CREATED` | Creates `revenue_recognition_schedules` + `invoice_schedules` |
| `ORDER_CANCELLED` / `PLAN_CANCELLED` | FUTURE recognitions → CANCELLED |
| `ORDER_RENEWAL` | New recognition + invoice cycles created |
| `ORDER_RETURNED` (pickup complete) | PROCESSED recognitions → INVALIDATED |
| `SWAP_PAIR_FULFILLED` | Deferred revenue transferred to new item |
| `SWAP_PAIR_UNDO_COMPLETION` | Swap effects reversed |

**Lag**: Furbooks reflects SMS state with hours of delay. Do not expect real-time consistency.

---

## 13. Business Rules & Gotchas

- `invoice_cycles ≠ revenue_recognitions` — different tables, never substitute one for the other
- `invoiceable_group_id ≠ customer_id` — one customer can have multiple invoiceable groups
- **ONESHOT recognition**: some orders (pre-paid, one-time) recognize all revenue in a single cycle — not a recurring pattern; exclude or handle separately in forecasting
- `recognition_type = 'ACCRUAL'` → revenue recognized before payment (invoice = unpaid or credit notes issude)
- `recognition_type = 'DEFERRAL'` → revenue recognized after payment received
- NPA customers in `provisional_invoice_cycles` → excluded from standard MRR until CONVERTED
- `charged_till_date` on items = revenue recognized up to this date (not tenure_end_date)
- Items in `RENEWAL_OVERDUE` still generate revenue (monthly overdue billing) — include in active base
- Swap creates new item + cancels old: old revenue → CANCELLED/INVALIDATED, new item starts fresh
- `enrichment_id` links to `enrichments` table for manual adjustment context (added Mar 2026)
- `rented_products` table is **empty in production** — use `items` for active subscriber count
- `monetary_components` is VARCHAR in Redshift (not JSONB) — `json_extract_path_text()` works on VARCHAR
- `is_migrated = 'false'` is **mandatory** on `revenue_recognitions` and `invoice_cycles` — 713K legacy rows are excluded this way
- Tax rates in JSON are decimal fractions: `0.09` = 9% (not `9.0`)
- `return_items.state` uses `PENDING` as initial state (not `CREATED`)
- `renewals.entity_type` = `BUNDLE` is high-volume (~1.7M rows) — same cardinality as `ITEM`; include in renewal rate calculations
- `provisional_invoice_cycles.state` includes `INVALIDATED` (live data confirmed) in addition to documented states
