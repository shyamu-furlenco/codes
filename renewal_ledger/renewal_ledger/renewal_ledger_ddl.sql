-- =============================================================================
-- Renewal Ledger — Redshift DDL
-- Purpose : Physical append-only ledger for subscription renewal events.
--           One row per user × item × renewal transaction.
-- DISTKEY  : user_id   — even spread; commonly joined in downstream queries
-- SORTKEY  : payment_date — most common filter for renewal reporting
-- TBD cols : revenue_loss_date, revenue_loss, brpu — logic pending Akshay call
-- =============================================================================

CREATE TABLE renewal_ledger (

    -- ------------------------------------------------------------------
    -- Product / Entity
    -- ------------------------------------------------------------------
    entity_type             VARCHAR(50)     NOT NULL,          -- 'Item' or 'Composite Item'
    entity_id               BIGINT          NOT NULL,
    bundle_id               BIGINT,                            -- NULL for standalone items
    entity_name             VARCHAR(255)    NOT NULL,
    base_price              NUMERIC(12,2)   NOT NULL,

    -- ------------------------------------------------------------------
    -- User
    -- ------------------------------------------------------------------
    user_id                 BIGINT          NOT NULL,
    contact                 VARCHAR(20)     NOT NULL,
    user_name               VARCHAR(255)    NOT NULL,
    email_id                VARCHAR(255)    NOT NULL,
    fur_id                  VARCHAR(100)    NOT NULL,          -- Furlenco internal subscriber ID

    -- ------------------------------------------------------------------
    -- Order
    -- ------------------------------------------------------------------
    order_id                BIGINT          NOT NULL,
    order_plan              VARCHAR(100)    NOT NULL,
    order_coupon            VARCHAR(100),                      -- coupon applied at order creation
    order_date              DATE            NOT NULL,
    activation_date         DATE            NOT NULL,
    order_type              VARCHAR(20)     NOT NULL,          -- 'New' | 'Upsell' | 'Swap'
    return_request_date     DATE,
    pickup_date             DATE,

    -- ------------------------------------------------------------------
    -- Revenue Loss (TBD — definitions pending Akshay clarification)
    -- ------------------------------------------------------------------
    revenue_loss_date       DATE,                             -- TBD: exact date event to use
    revenue_loss            NUMERIC(12,2),                    -- TBD: calculation formula

    -- ------------------------------------------------------------------
    -- Return / Pickup
    -- ------------------------------------------------------------------
    return_type             VARCHAR(50),
    pickup_type             VARCHAR(50),

    -- ------------------------------------------------------------------
    -- Autopay
    -- ------------------------------------------------------------------
    is_migrated_for_evolve  BOOLEAN         NOT NULL DEFAULT FALSE,
    is_autopay_enabled      BOOLEAN         NOT NULL DEFAULT FALSE,
    autopay_activation_date DATE,
    autopay_deactivation_date DATE,

    -- ------------------------------------------------------------------
    -- Discounts & Coupons
    -- ------------------------------------------------------------------
    ufdiscount_config       VARCHAR(100),
    ufdiscount_amt          NUMERIC(12,2),
    coupon                  VARCHAR(100),
    coupon_discount_amount  NUMERIC(12,2),
    renewal_discountfactor  NUMERIC(12,2),
    coupon_amount_per_month NUMERIC(12,2),
    uf_plan                 VARCHAR(20),                      -- tenure string (e.g., '12M') — Furbooks > SMS
    uf_discount_percentage  NUMERIC(5,2),                     -- discount percentage — Furbooks

    -- ------------------------------------------------------------------
    -- Payment / Billing
    -- ------------------------------------------------------------------
    payment_date            TIMESTAMP,                        -- NULL for non-payment events (return, plan cancellation)
    charge_till_date        DATE,
    applicable_on           DATE,                             -- NULL for non-renewal events

    -- ------------------------------------------------------------------
    -- Revenue Metrics
    -- ------------------------------------------------------------------
    brpu                    NUMERIC(12,2),                    -- TBD: Base Revenue Per Unit — pending definition
    arpu                    NUMERIC(12,2)   NOT NULL,

    -- ------------------------------------------------------------------
    -- TTO (Transfer to Ownership)
    -- ------------------------------------------------------------------
    tto_amount              NUMERIC(12,2),
    tto_coupon              VARCHAR(100),

    -- ------------------------------------------------------------------
    -- Value-Added Services (type-based pivot — 5 groups, each with amount + per_month)
    -- RENTAL/UNLMTD variants merged into shared columns; use vertical to distinguish.
    -- ------------------------------------------------------------------
    delivery_charge_amount          NUMERIC(12,2),
    delivery_charge_per_month       NUMERIC(12,2),
    ac_installation_amount          NUMERIC(12,2),
    ac_installation_per_month       NUMERIC(12,2),
    flexi_cancellation_amount       NUMERIC(12,2),   -- FLEXI_CANCELLATION + UNLMTD_FLEXI_CANCELLATION merged
    flexi_cancellation_per_month    NUMERIC(12,2),
    care_program_amount             NUMERIC(12,2),   -- FURLENCO_CARE_PROGRAM + UNLMTD_FURLENCO_CARE_PROGRAM merged
    care_program_per_month          NUMERIC(12,2),
    swap_fee_amount                 NUMERIC(12,2),   -- REACTIVE_SWAP_FEE + UNLMTD_SWAP merged
    swap_fee_per_month              NUMERIC(12,2),

    -- ------------------------------------------------------------------
    -- Transaction
    -- ------------------------------------------------------------------
    transaction_type        VARCHAR(20)     NOT NULL,         -- 'Acquisition' | 'Renewal' | 'Swap' | 'TTO' | 'Return' | 'Plan Cancellation'
    transaction_id          BIGINT          NOT NULL,
    transaction_type_detail VARCHAR(100),                     -- renewal type, FULL/PARTIAL for exits

    -- ------------------------------------------------------------------
    -- Segmentation & Vertical
    -- ------------------------------------------------------------------
    acquisition_segment     VARCHAR(100),                      -- from segmentation_evolve
    segment_snapshot        VARCHAR(100),                      -- from segmentation_evolve
    vertical                VARCHAR(20)     NOT NULL,          -- 'UNLMTD' | 'FURLENCO_RENTAL'

    -- ------------------------------------------------------------------
    -- NPA Status
    -- ------------------------------------------------------------------
    status                  BOOLEAN,                           -- currently_npa flag

    -- ------------------------------------------------------------------
    -- Customer Type
    -- ------------------------------------------------------------------
    cx_type                 DATE,                              -- MIN(activation_date) of user's active items at transaction date

    -- ------------------------------------------------------------------
    -- Audit
    -- ------------------------------------------------------------------
    updated_at              TIMESTAMP       NOT NULL DEFAULT GETDATE()

)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (payment_date);


-- =============================================================================
-- Constraints (Redshift does not enforce CHECK, but documents intent)
-- =============================================================================

-- VALID VALUES (informational — enforced in ETL layer):
--   entity_type             IN ('ITEM', 'ATTACHMENT', 'BUNDLE', 'COMPOSITE_ITEM', 'PLAN')
--   order_type              IN ('New', 'Upsell', 'Swap In', 'Swap Out', 'TTO', 'Return', 'Plan Cancellation')
--   transaction_type        IN ('Acquisition', 'Renewal', 'Swap', 'TTO', 'Return', 'Plan Cancellation')
--   transaction_type_detail IN ('EXPLICIT_RENEWAL', 'AUTO_RENEWAL', 'FULL', 'PARTIAL', NULL)
--   vertical                IN ('UNLMTD', 'FURLENCO_RENTAL')


-- =============================================================================
-- Dev alias (run in dev schema first before promoting to prod)
-- =============================================================================
-- CREATE TABLE dev.renewal_ledger ( ... ) -- same body as above


-- =============================================================================
-- Quick smoke-test insert (1 sample row — replace placeholder values)
-- =============================================================================
/*
INSERT INTO renewal_ledger (
    entity_type, entity_id, entity_name, base_price,
    user_id, contact, user_name, email_id, fur_id,
    order_id, order_plan, order_date, activation_date, order_type,
    is_migrated_for_evolve, is_autopay_enabled,
    payment_date, charge_till_date, applicable_on,
    arpu,
    transaction_type, transaction_id, transaction_type_detail,
    vertical
) VALUES (
    'Item', 1001, 'Test Sofa', 999.00,
    5001, '9999999999', 'Test User', 'test@example.com', 'FUR-5001',
    8001, '12M', '2024-01-01', '2024-01-15', 'New',
    FALSE, TRUE,
    '2025-01-15', '2025-02-14', '2025-01-15',
    999.00,
    'Renewal', 99001, 'AUTO_RENEWAL',
    'FURLENCO'
);
*/
