-- =============================================================================
-- Renewal Ledger — End-to-End Example
-- =============================================================================
-- Scenario:
--   Customer "Rahul Sharma" rents a 3-Seater Sofa on a 12-month plan.
--   He also adds a Protection Plan (VAS) at each renewal.
--   He makes 3 renewal payments (Feb, Mar, Apr 2024) then requests a return.
--   Pickup happens in May 2024 — that is his exit from the system.
--
-- This file shows:
--   1. Mock source data (what each upstream table looks like)
--   2. The transformation SELECT (same logic as renewal_ledger_insert.sql)
--   3. The resulting renewal_ledger rows
-- =============================================================================


-- =============================================================================
-- SECTION 1 — MOCK SOURCE DATA
-- (In production these are real tables in their respective databases.)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- gringotts_evolve.Payments — one row per successful payment
-- -----------------------------------------------------------------------------
-- payment_id | amount  | status | created_at (UTC)     | customer_identifier
-- -----------+---------+--------+----------------------+--------------------
--  9001      | 1200.00 |   2    | 2024-02-10 01:30:00  | FUR-1001   ← Feb renewal
--  9002      | 1200.00 |   2    | 2024-03-10 01:30:00  | FUR-1001   ← Mar renewal
--  9003      | 1050.00 |   2    | 2024-04-10 01:30:00  | FUR-1001   ← Apr renewal (coupon applied)

-- -----------------------------------------------------------------------------
-- order_management_systems_evolve.renewal_transactions
-- -----------------------------------------------------------------------------
-- id   | payment_id | user_id | vertical  | state
-- -----+------------+---------+-----------+--------
-- 301  |   9001     |  1001   | FURLENCO  | COMPLETED
-- 302  |   9002     |  1001   | FURLENCO  | COMPLETED
-- 303  |   9003     |  1001   | FURLENCO  | COMPLETED

-- -----------------------------------------------------------------------------
-- order_management_systems_evolve.renewals — one row per item per renewal_transaction
-- -----------------------------------------------------------------------------
-- id  | renewal_transaction_id | entity_type | entity_id | type              | applicable_on | state
-- ----+------------------------+-------------+-----------+-------------------+---------------+----------
-- 401 |   301                  | ITEM        |   201     | EXPLICIT_RENEWAL  | 2024-02-10    | APPLIED
-- 402 |   302                  | ITEM        |   201     | AUTO_RENEWAL      | 2024-03-10    | APPLIED
-- 403 |   303                  | ITEM        |   201     | AUTO_RENEWAL      | 2024-04-10    | APPLIED

-- -----------------------------------------------------------------------------
-- order_management_systems_evolve.items
-- -----------------------------------------------------------------------------
-- id  | name                      | bundle_id
-- ----+---------------------------+----------
-- 201 | Wakefit 3-Seater Sofa     | NULL       ← standalone ITEM (not in a bundle)

-- -----------------------------------------------------------------------------
-- order_management_systems_evolve.Value_Added_Services — protection plan attached each month
-- payment_details JSON: {"payableAfterPaymentOffers": {"byCashPostTax": 150.00}}
-- -----------------------------------------------------------------------------
-- id  | user_action_id | entity_id | entity_type | user_action_type      | state  | per_month_amount
-- ----+----------------+-----------+-------------+-----------------------+--------+-----------------
-- 501 |   301          |   201     | ITEM        | RENEWAL_TRANSACTION   | ACTIVE |   150.00
-- 502 |   302          |   201     | ITEM        | RENEWAL_TRANSACTION   | ACTIVE |   150.00
-- 503 |   303          |   201     | ITEM        | RENEWAL_TRANSACTION   | ACTIVE |   150.00

-- -----------------------------------------------------------------------------
-- furbooks_evolve.revenue_recognitions
-- monetary_components JSON: {"postTaxAmount": 1200.00, "discounts": []}
-- -----------------------------------------------------------------------------
-- external_reference_id | external_reference_type | accountable_entity_type | start_date  | end_date    | state
-- ----------------------+-------------------------+-------------------------+-------------+-------------+-------
--  401                  | RENEWAL                 | ITEM                    | 2024-02-10  | 2024-03-09  | ACTIVE
--  402                  | RENEWAL                 | ITEM                    | 2024-03-10  | 2024-04-09  | ACTIVE
--  403                  | RENEWAL                 | ITEM                    | 2024-04-10  | 2024-05-09  | ACTIVE

-- -----------------------------------------------------------------------------
-- sms.users
-- -----------------------------------------------------------------------------
-- id   | mobile      | full_name      | email
-- -----+-------------+----------------+---------------------------
-- 1001 | 9876543210  | Rahul Sharma   | rahul.sharma@gmail.com

-- -----------------------------------------------------------------------------
-- sms.subscriptions (links order → charge_till_date)
-- -----------------------------------------------------------------------------
-- id   | order_id | charge_till_date | is_migrated_for_evolve
-- -----+----------+------------------+------------------------
-- 701  |  5001    |   2024-05-09     |  TRUE

-- -----------------------------------------------------------------------------
-- sms.autopay_mandates
-- -----------------------------------------------------------------------------
-- id  | user_id | order_id | activated_at | deactivated_at
-- ----+---------+----------+--------------+---------------
-- 801 |  1001   |  5001    | 2024-01-15   | NULL           ← still active

-- -----------------------------------------------------------------------------
-- sms.return_requests
-- -----------------------------------------------------------------------------
-- id   | order_id | return_type         | requested_at
-- -----+----------+---------------------+--------------
-- 901  |  5001    | Customer Initiated  | 2024-04-20

-- -----------------------------------------------------------------------------
-- sms.pickups
-- -----------------------------------------------------------------------------
-- id   | return_request_id | pickup_type | pickup_date
-- -----+-------------------+-------------+------------
-- 1001 |   901             | Scheduled   | 2024-05-05

-- -----------------------------------------------------------------------------
-- furbooks.orders (acquisition-level order attributes)
-- -----------------------------------------------------------------------------
-- id   | plan_name | coupon_code | order_date  | activated_at | order_type
-- -----+-----------+-------------+-------------+--------------+-----------
-- 5001 | 12M       | WELCOME10   | 2024-01-01  | 2024-01-10   | New


-- =============================================================================
-- SECTION 2 — THE TRANSFORMATION
-- (Mirrors renewal_ledger_insert.sql using the mock data above)
-- =============================================================================

WITH

-- VAS ranked: top 2 VAS per renewal_transaction by post-tax amount
vas_ranked AS (
    SELECT
        user_action_id,
        MAX(CASE WHEN rn = 1 THEN vas_name        END) AS vas1_name,
        MAX(CASE WHEN rn = 1 THEN amount           END) AS vas1_amount,
        MAX(CASE WHEN rn = 1 THEN per_month_amount END) AS vas1_per_month,
        MAX(CASE WHEN rn = 2 THEN vas_name        END) AS vas2_name,
        MAX(CASE WHEN rn = 2 THEN amount           END) AS vas2_amount,
        MAX(CASE WHEN rn = 2 THEN per_month_amount END) AS vas2_per_month
    FROM (
        SELECT
            user_action_id,
            vas_name,
            json_extract_path_text(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')::FLOAT AS amount,
            per_month_amount,
            ROW_NUMBER() OVER (
                PARTITION BY user_action_id
                ORDER BY json_extract_path_text(payment_details, 'payableAfterPaymentOffers', 'byCashPostTax')::FLOAT DESC
            ) AS rn
        FROM order_management_systems_evolve.Value_Added_Services
        WHERE state <> 'CANCELLED'
          AND user_action_type = 'RENEWAL_TRANSACTION'
    )
    WHERE rn <= 2
    GROUP BY user_action_id
)

SELECT

    -- Product / Entity
    r.entity_type                                       AS entity_type,          -- 'ITEM'
    r.entity_id                                         AS entity_id,            -- 201
    it.bundle_id                                        AS bundle_id,            -- NULL (standalone item)
    COALESCE(it.name, itt.name)                         AS entity_name,          -- 'Wakefit 3-Seater Sofa'
    NULL::NUMERIC(12,2)                                 AS base_price,           -- TBD

    -- User
    rt.user_id                                          AS user_id,              -- 1001
    u.mobile                                            AS contact,              -- '9876543210'
    u.full_name                                         AS user_name,            -- 'Rahul Sharma'
    u.email                                             AS email_id,             -- 'rahul.sharma@gmail.com'
    pay.customer_identifier                             AS fur_id,               -- 'FUR-1001'

    -- Order (acquisition-level, same on every renewal row for this customer)
    o.id                                                AS order_id,             -- 5001
    o.plan_name                                         AS order_plan,           -- '12M'
    o.coupon_code                                       AS order_coupon,         -- 'WELCOME10'
    o.order_date::DATE                                  AS order_date,           -- 2024-01-01
    o.activated_at::DATE                                AS activation_date,      -- 2024-01-10  ← ONBOARDING DATE
    o.order_type                                        AS order_type,           -- 'New'
    ret.requested_at::DATE                              AS return_request_date,  -- 2024-04-20  ← EXIT SIGNAL
    pk.pickup_date::DATE                                AS pickup_date,          -- 2024-05-05  ← EXIT CONFIRMED

    -- Revenue Loss (CTD + 1 day after pickup is confirmed)
    (sub.charge_till_date + interval '1 day')::DATE     AS revenue_loss_date,    -- 2024-05-10
    NULL::NUMERIC(12,2)                                 AS revenue_loss,         -- TBD formula

    -- Return / Pickup type
    ret.return_type                                     AS return_type,          -- 'Customer Initiated'
    pk.pickup_type                                      AS pickup_type,          -- 'Scheduled'

    -- Autopay
    sub.is_migrated_for_evolve                          AS is_migrated_for_evolve, -- TRUE
    CASE
        WHEN am.id IS NOT NULL AND am.deactivated_at IS NULL THEN TRUE
        ELSE FALSE
    END                                                 AS is_autopay_enabled,   -- TRUE
    am.activated_at::DATE                               AS autopay_activation_date,   -- 2024-01-15
    am.deactivated_at::DATE                             AS autopay_deactivation_date, -- NULL

    -- Discounts & Coupons (renewal-time, not acquisition-time)
    NULL                                                AS ufdiscount_config,    -- TBD (SMS)
    NULL::NUMERIC(12,2)                                 AS ufdiscount_amt,       -- TBD (SMS)
    NULL                                                AS coupon,               -- TBD (SMS)
    NULL::NUMERIC(12,2)                                 AS coupon_discount_amount, -- TBD (SMS)
    NULL::NUMERIC(12,2)                                 AS renewal_discountfactor, -- TBD (SMS)
    NULL::NUMERIC(12,2)                                 AS coupon_amount_per_month, -- TBD (SMS)

    -- Payment / Billing
    (pay.created_at + interval '330 minutes')::DATE     AS payment_date,         -- IST date
    sub.charge_till_date                                AS charge_till_date,     -- 2024-05-09
    r.applicable_on                                     AS applicable_on,        -- e.g. 2024-02-10

    -- Revenue Metrics
    NULL::NUMERIC(12,2)                                 AS brpu,                 -- TBD
    pay.amount                                          AS arpu,                 -- 1200.00 / 1050.00

    -- TTO
    NULL::NUMERIC(12,2)                                 AS tto_amount,           -- NULL (not a TTO)
    NULL                                                AS tto_coupon,

    -- VAS (Protection Plan)
    vr.vas1_name                                        AS vas1,                 -- 'Protection Plan'
    vr.vas1_amount                                      AS vas1_amount,          -- 150.00
    vr.vas1_per_month                                   AS per_month_vas1,       -- 150.00
    vr.vas2_name                                        AS vas2,                 -- NULL (only 1 VAS here)
    vr.vas2_amount                                      AS vas2_amount,          -- NULL
    vr.vas2_per_month                                   AS per_month_vas2,       -- NULL

    -- Transaction
    'Renewal'                                           AS transaction_type,     -- always 'Renewal'
    pay.id                                              AS transaction_id,       -- 9001 / 9002 / 9003
    r.type                                              AS transaction_type_detail, -- EXPLICIT / AUTO

    -- Segmentation
    NULL                                                AS acquisition_segment,  -- TBD (SMS)
    NULL                                                AS segment_snapshot,     -- TBD (SMS)
    rt.vertical                                         AS vertical,             -- 'FURLENCO'

    -- Audit
    GETDATE()                                           AS updated_at

FROM gringotts_evolve.Payments pay

    JOIN order_management_systems_evolve.renewal_transactions rt
        ON rt.payment_id = pay.id

    JOIN order_management_systems_evolve.renewals r
        ON r.renewal_transaction_id = rt.id

    LEFT JOIN order_management_systems_evolve.items it
        ON it.bundle_id = r.entity_id AND r.entity_type = 'BUNDLE'

    LEFT JOIN order_management_systems_evolve.items itt
        ON itt.id = r.entity_id AND r.entity_type = 'ITEM'

    LEFT JOIN furbooks_evolve.revenue_recognitions rr
        ON rr.external_reference_id = r.id
       AND rr.external_reference_type = 'RENEWAL'
       AND rr.accountable_entity_type = r.entity_type
       AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')

    LEFT JOIN furbooks.orders o
        ON o.id = pay.order_id                          -- ⚠️ FK to confirm

    LEFT JOIN sms.users u
        ON u.id = rt.user_id

    LEFT JOIN sms.subscriptions sub
        ON sub.order_id = o.id

    LEFT JOIN sms.autopay_mandates am
        ON am.user_id = rt.user_id AND am.order_id = o.id

    LEFT JOIN sms.return_requests ret
        ON ret.order_id = o.id

    LEFT JOIN sms.pickups pk
        ON pk.return_request_id = ret.id

    LEFT JOIN vas_ranked vr
        ON vr.user_action_id = rt.id

WHERE
    pay.status = 2
    AND r.state NOT IN ('CANCELLED')
    AND (pay.created_at + interval '330 minutes') >= '2024-02-01'
    AND (pay.created_at + interval '330 minutes') <  '2024-05-01'

    AND NOT EXISTS (
        SELECT 1 FROM renewal_ledger rl WHERE rl.transaction_id = pay.id
    );


-- =============================================================================
-- SECTION 3 — EXPECTED OUTPUT IN renewal_ledger
-- What 3 rows look like after the INSERT above runs
-- =============================================================================

/*

CUSTOMER LIFECYCLE TIMELINE
----------------------------
2024-01-01  order_date          ← placed the order
2024-01-10  activation_date     ← sofa delivered, subscription starts  (ONBOARDED)
2024-01-15  autopay_activation_date
2024-02-10  payment_date row 1  ← Renewal #1 (explicit, Rahul clicked renew)
2024-03-10  payment_date row 2  ← Renewal #2 (auto-renewal)
2024-04-10  payment_date row 3  ← Renewal #3 (auto-renewal, coupon applied)
2024-04-20  return_request_date ← Rahul requests pickup              (EXIT SIGNAL)
2024-05-05  pickup_date         ← sofa collected                     (EXIT CONFIRMED)
2024-05-10  revenue_loss_date   ← CTD + 1 (charge_till_date 2024-05-09 + 1 day)


ROW 1 — February renewal
-------------------------
transaction_id          : 9001
payment_date            : 2024-02-10
transaction_type_detail : EXPLICIT_RENEWAL
arpu                    : 1200.00
applicable_on           : 2024-02-10
charge_till_date        : 2024-05-09
activation_date         : 2024-01-10   ← onboarding date stamped on every row
return_request_date     : 2024-04-20   ← populated once return is raised (backfill or at load time)
pickup_date             : 2024-05-05
revenue_loss_date       : 2024-05-10
is_autopay_enabled      : TRUE
vas1                    : Protection Plan
vas1_amount             : 150.00
per_month_vas1          : 150.00
entity_name             : Wakefit 3-Seater Sofa
order_plan              : 12M
order_coupon            : WELCOME10
vertical                : FURLENCO

ROW 2 — March renewal
----------------------
transaction_id          : 9002
payment_date            : 2024-03-10
transaction_type_detail : AUTO_RENEWAL
arpu                    : 1200.00
applicable_on           : 2024-03-10
(all other columns identical to row 1 — same customer, same item, same order)

ROW 3 — April renewal (discount applied this month)
-----------------------------------------------------
transaction_id          : 9003
payment_date            : 2024-04-10
transaction_type_detail : AUTO_RENEWAL
arpu                    : 1050.00     ← 150 coupon discount reflected here
applicable_on           : 2024-04-10
(return_request_date and pickup_date already captured from return_requests / pickups join)

READING THE LEDGER FOR THIS CUSTOMER
--------------------------------------
SELECT *
FROM renewal_ledger
WHERE user_id = 1001
ORDER BY payment_date;

→ 3 rows returned.
→ activation_date = 2024-01-10 on every row  (onboarding)
→ pickup_date     = 2024-05-05 on every row  (exit)
→ Between them: 3 renewal events, each as a new appended row.

To get the full lifecycle summary per customer:
SELECT
    user_id,
    user_name,
    fur_id,
    MIN(activation_date)      AS onboarded_on,
    MAX(pickup_date)          AS exited_on,
    COUNT(*)                  AS total_renewals,
    SUM(arpu)                 AS total_revenue,
    MIN(payment_date)         AS first_renewal,
    MAX(payment_date)         AS last_renewal
FROM renewal_ledger
WHERE user_id = 1001
GROUP BY 1, 2, 3;

Result:
user_id | user_name     | fur_id   | onboarded_on | exited_on  | total_renewals | total_revenue | first_renewal | last_renewal
--------|---------------|----------|--------------|------------|----------------|---------------|---------------|-------------
1001    | Rahul Sharma  | FUR-1001 | 2024-01-10   | 2024-05-05 |       3        |    3450.00    | 2024-02-10    | 2024-04-10

*/
