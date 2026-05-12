WITH base AS (
    SELECT
        it.id AS item_id,
        it.state,
		activation_date,
        json_extract_path_text(it.user_details, 'displayId') AS fur_id
    FROM order_management_systems_evolve.items AS it
    WHERE it.state IN ('ACTIVE', 'RENEWAL_OVERDUE')
)

, first_cycle AS (
    -- Find earliest cycle start across both RR and PIC
    SELECT
        b.item_id,
		b.activation_date,
        MIN(cycle_start) AS first_cycle_date
    FROM base AS b
    JOIN (
        SELECT accountable_entity_id, start_date AS cycle_start
        FROM furbooks_evolve.revenue_recognitions
        WHERE accountable_entity_type = 'ITEM'
          AND state NOT IN ('CANCELLED', 'INVALIDATED')

        UNION ALL

        SELECT accountable_entity_id, start_date AS cycle_start
        FROM furbooks_evolve.provisional_invoice_cycles
        WHERE accountable_entity_type = 'ITEM'
    ) AS cycles ON b.item_id = cycles.accountable_entity_id
    GROUP BY b.item_id, b.activation_date
)

, rr_amount AS (
    SELECT
        b.item_id,
		b.activation_date,
        COALESCE(
            SUM(
                NULLIF(json_extract_path_text(rr.monetary_components, 'taxableAmount'), '')::NUMERIC
            ), 0
        ) AS rr_taxable_amount
    FROM base AS b
    LEFT JOIN furbooks_evolve.revenue_recognitions AS rr
        ON b.item_id = rr.accountable_entity_id
        AND rr.accountable_entity_type = 'ITEM'
        AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')
        AND rr.start_date >= 'February 01, 2026' AND rr.start_date < 'March 01, 2026'
    GROUP BY b.item_id, b.activation_date
)

, pic_amount AS (
    SELECT
        b.item_id,
		b.activation_date,
        COALESCE(
            SUM(
                NULLIF(json_extract_path_text(pic.current_monetary_components, 'taxableAmount'), '')::NUMERIC
            ), 0
        ) AS pic_taxable_amount
    FROM base AS b
    LEFT JOIN furbooks_evolve.provisional_invoice_cycles AS pic
        ON b.item_id = pic.accountable_entity_id
        AND pic.accountable_entity_type = 'ITEM'
        AND pic.start_date >= 'February 01, 2026' AND pic.start_date < 'March 01, 2026'
    GROUP BY b.item_id, b.activation_date
)

, final AS (
    SELECT
        b.item_id,
		b.activation_date,
        b.fur_id,
        b.state,
        f.first_cycle_date,
        r.rr_taxable_amount,
        p.pic_taxable_amount,
        r.rr_taxable_amount + p.pic_taxable_amount AS total_taxable_amount,
        CASE
            WHEN ROUND(COALESCE(r.rr_taxable_amount, 0), 2)
               + ROUND(COALESCE(p.pic_taxable_amount, 0), 2) >= 1
            THEN 'OK'
            ELSE 'ISSUE'
        END AS status
    FROM base AS b
    JOIN rr_amount   AS r ON b.item_id = r.item_id
    JOIN pic_amount  AS p ON b.item_id = p.item_id
    LEFT JOIN first_cycle AS f ON b.item_id = f.item_id
)

SELECT * FROM final
WHERE status <> 'OK'
  AND total_taxable_amount = 0
  AND first_cycle_date < 'March 01, 2026'   -- ← exclude March+ acquisitions
ORDER BY item_id 

-- ----------------------------------------------------------------------------------
-- Item’s current cycle is cancel in rr and same cycle is not present in provisional, but current_month cycle is present
-- 62565, 34807

-- item is present in item table as RO(renewal overdue) but in furbooks its missing from couple of months.
-- 70696, 


-- item is present in item table as active but in furbooks its missing from couple of months.
-- 1255445