-- ============================================================
-- NPA Bucket Classification
-- Identifies active/RO items with zero Feb 2026 revenue and
-- categorises each into the root-cause bucket.
--
-- Buckets (in CASE priority order):
--   RR_CANCELLED_NO_PIC_FALLBACK        Feb RR(s) all cancelled/invalidated, no PIC replacement
--   INVOICE_SCHEDULE_ABORTED            Invoice schedule is CANCELLED or INVALIDATED
--   INVOICE_SCHEDULE_COMPLETED_NO_RENEWAL All schedules COMPLETED, no active/pending one exists
--   PIC_ZERO_AMOUNT                     PIC exists for Feb but taxableAmount = 0
--   DROPPED_FROM_PIPELINE               Had history, active schedule, but Feb cycle not generated
--   UNKNOWN                             Doesn't fit any bucket above
-- ============================================================

WITH base AS (
    SELECT
        it.id                                                        AS item_id,
        it.state,
        it.activation_date,
        json_extract_path_text(it.user_details, 'displayId')         AS fur_id
    FROM order_management_systems_evolve.items AS it
    WHERE it.state IN ('ACTIVE', 'RENEWAL_OVERDUE')
)

-- ── Feb 2026 RRs (all states, including cancelled) ───────────────────────────
, feb_rr_all AS (
    SELECT
        accountable_entity_id                                                              AS item_id,
        state,
        NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::NUMERIC  AS taxable_amount
    FROM furbooks_evolve.revenue_recognitions
    WHERE accountable_entity_type = 'ITEM'
      AND deleted_at IS NULL                          -- soft-delete guard (ORM applies this; we must too)
      AND start_date >= 'February 01, 2026'
      AND start_date  < 'March 01, 2026'
)

-- ── Active (non-cancelled) Feb 2026 RR totals ────────────────────────────────
, feb_rr_active AS (
    SELECT
        item_id,
        SUM(COALESCE(taxable_amount, 0))  AS rr_taxable_amount,
        COUNT(*)                           AS rr_count
    FROM feb_rr_all
    WHERE state NOT IN ('CANCELLED', 'INVALIDATED')
    GROUP BY item_id
)

-- ── Cancelled/invalidated Feb 2026 RR counts ─────────────────────────────────
, feb_rr_cancelled AS (
    SELECT
        item_id,
        COUNT(*) AS cancelled_rr_count
    FROM feb_rr_all
    WHERE state IN ('CANCELLED', 'INVALIDATED')
    GROUP BY item_id
)

-- ── Feb 2026 provisional invoice cycles ──────────────────────────────────────
, feb_pic AS (
    SELECT
        accountable_entity_id                                                                             AS item_id,
        SUM(
            COALESCE(
                NULLIF(json_extract_path_text(current_monetary_components, 'taxableAmount'), '')::NUMERIC,
                0
            )
        )                                                                                                 AS pic_taxable_amount,
        COUNT(*) AS pic_count
    FROM furbooks_evolve.provisional_invoice_cycles
    WHERE accountable_entity_type = 'ITEM'
      AND start_date >= 'February 01, 2026'
      AND start_date  < 'March 01, 2026'
    GROUP BY accountable_entity_id
)

-- ── Earliest billing cycle date (RR + PIC combined) ──────────────────────────
, first_cycle AS (
    SELECT
        b.item_id,
        MIN(cycle_start) AS first_cycle_date
    FROM base AS b
    JOIN (
        SELECT accountable_entity_id, start_date AS cycle_start
        FROM furbooks_evolve.revenue_recognitions
        WHERE accountable_entity_type = 'ITEM'
          AND deleted_at IS NULL
          AND state NOT IN ('CANCELLED', 'INVALIDATED')

        UNION ALL

        SELECT accountable_entity_id, start_date AS cycle_start
        FROM furbooks_evolve.provisional_invoice_cycles
        WHERE accountable_entity_type = 'ITEM'
    ) AS cycles ON b.item_id = cycles.accountable_entity_id
    GROUP BY b.item_id
)

-- ── Invoice schedule health per item ─────────────────────────────────────────
-- An item can have multiple schedules (e.g. after renewal/restart).
-- We flag what schedule states exist so we can identify root cause.
, invoice_schedule_status AS (
    SELECT
        accountable_entity_id                                                                  AS item_id,
        COUNT(*)                                                                               AS total_schedule_count,
        SUM(CASE WHEN state IN ('STARTED', 'PENDING')      THEN 1 ELSE 0 END)                 AS active_schedule_count,
        SUM(CASE WHEN state IN ('CANCELLED', 'INVALIDATED') THEN 1 ELSE 0 END)                AS aborted_schedule_count,
        SUM(CASE WHEN state = 'COMPLETED'                  THEN 1 ELSE 0 END)                 AS completed_schedule_count
    FROM furbooks_evolve.invoice_schedules
    WHERE accountable_entity_type = 'ITEM'
    GROUP BY accountable_entity_id
)

-- ── Most recent active RR before Feb 2026 (confirms prior history) ────────────
, last_active_rr_before_feb AS (
    SELECT
        accountable_entity_id AS item_id,
        MAX(start_date)       AS last_rr_date
    FROM furbooks_evolve.revenue_recognitions
    WHERE accountable_entity_type = 'ITEM'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED', 'INVALIDATED')
      AND start_date < 'February 01, 2026'
    GROUP BY accountable_entity_id
)

-- ── Combine everything ────────────────────────────────────────────────────────
, combined AS (
    SELECT
        b.item_id,
        b.fur_id,
        b.state                                                                   AS item_state,
        b.activation_date,
        fc.first_cycle_date,

        -- Feb 2026 revenue signals
        COALESCE(ra.rr_taxable_amount,  0)                                        AS rr_feb_amount,
        COALESCE(fp.pic_taxable_amount, 0)                                        AS pic_feb_amount,
        COALESCE(ra.rr_taxable_amount,  0) + COALESCE(fp.pic_taxable_amount, 0)   AS total_feb_amount,
        COALESCE(ra.rr_count,           0)                                        AS feb_active_rr_count,
        COALESCE(rc.cancelled_rr_count, 0)                                        AS feb_cancelled_rr_count,
        COALESCE(fp.pic_count,          0)                                        AS feb_pic_count,

        -- Invoice schedule signals
        COALESCE(iss.total_schedule_count,     0)                                 AS total_schedule_count,
        COALESCE(iss.active_schedule_count,    0)                                 AS active_schedule_count,
        COALESCE(iss.aborted_schedule_count,   0)                                 AS aborted_schedule_count,
        COALESCE(iss.completed_schedule_count, 0)                                 AS completed_schedule_count,

        -- Historical presence
        hr.last_rr_date AS last_rr_before_feb

    FROM base AS b
    LEFT JOIN feb_rr_active             AS ra  ON b.item_id = ra.item_id
    LEFT JOIN feb_rr_cancelled          AS rc  ON b.item_id = rc.item_id
    LEFT JOIN feb_pic                   AS fp  ON b.item_id = fp.item_id
    LEFT JOIN first_cycle               AS fc  ON b.item_id = fc.item_id
    LEFT JOIN invoice_schedule_status   AS iss ON b.item_id = iss.item_id
    LEFT JOIN last_active_rr_before_feb AS hr  ON b.item_id = hr.item_id
)

SELECT
    item_id,
    fur_id,
    item_state,
    activation_date,
    first_cycle_date,
    rr_feb_amount,
    pic_feb_amount,
    total_feb_amount,
    feb_active_rr_count,
    feb_cancelled_rr_count,
    feb_pic_count,
    total_schedule_count,
    active_schedule_count,
    aborted_schedule_count,
    completed_schedule_count,
    last_rr_before_feb,

    CASE
        -- ── Feb RR was cancelled/invalidated with no PIC to fall back on ──────
        -- Root cause: RR voided (swap/return/manual), replacement not created
        WHEN feb_cancelled_rr_count  > 0
         AND feb_active_rr_count    = 0
         AND feb_pic_count          = 0
            THEN 'RR_CANCELLED_NO_PIC_FALLBACK'

        -- ── Invoice schedule itself is aborted — billing broken at root ────────
        -- Root cause: schedule cancelled/invalidated without a new one started
        WHEN total_schedule_count     > 0
         AND active_schedule_count    = 0
         AND aborted_schedule_count   > 0
         AND completed_schedule_count = 0
            THEN 'INVOICE_SCHEDULE_ABORTED'

        -- ── Schedule completed but no renewal schedule was created ─────────────
        -- Root cause: tenure ended, renewal not picked up in Furbooks pipeline
        WHEN total_schedule_count     > 0
         AND active_schedule_count    = 0
         AND completed_schedule_count > 0
            THEN 'INVOICE_SCHEDULE_COMPLETED_NO_RENEWAL'

        -- ── PIC exists for Feb but amount is zero ─────────────────────────────
        -- Root cause: cycle created but monetary_components not populated correctly
        WHEN feb_pic_count  > 0
         AND pic_feb_amount = 0
         AND rr_feb_amount  = 0
            THEN 'PIC_ZERO_AMOUNT'

        -- ── Had history, active schedule, but Feb cycle simply not generated ──
        -- Root cause: pipeline gap — item dropped from cycle generation for Feb
        WHEN first_cycle_date       < 'February 01, 2026'
         AND feb_active_rr_count    = 0
         AND feb_cancelled_rr_count = 0
         AND feb_pic_count          = 0
            THEN 'DROPPED_FROM_PIPELINE'

        ELSE 'UNKNOWN'
    END AS bucket

FROM combined
WHERE total_feb_amount = 0                        -- exactly zero (matches original query scope)
  AND first_cycle_date < 'March 01, 2026'         -- exclude March+ acquisitions (same as missing_npa.sql)
ORDER BY bucket, item_id
