-- ============================================================
-- Swap Customer Detail Query
-- Returns one row per entity (ITEM / VAS / ATTACHMENT) across
-- all swaps for a customer via UNION ALL.
--
-- Per entity:
--   SWAP_IN  → first invoice cycle amount (what customer will pay)
--   SWAP_OUT → last  invoice cycle amount (what customer was paying)
--
-- INPUT: Replace the value below with either:
--   Option A — fur_id  : 'FUR-XXXXX'
--   Option B — phone   : '9876543210'
-- ============================================================

WITH

-- ─── 1. Find all swaps for this customer ─────────────────────────────────────
-- Lookup by fur_id (user_details->displayId) OR phone (user_details->contactNo).
-- All other CTEs are scoped to these swap IDs.
customer_swaps AS (
  SELECT
    s.id                                                                          AS swap_id,
    s.display_id                                                                  AS swap_display_id,
    s.state                                                                       AS swap_state,
    s.vertical,
    s.payment_id,
    s.created_at                                                                  AS swap_created_at,
    s.cancelled_at                                                                AS swap_cancelled_at,
    json_extract_path_text(s.user_details, 'displayId')                          AS fur_id,
    json_extract_path_text(s.user_details, 'name')                               AS customer_name,
    json_extract_path_text(s.user_details, 'contactNo')                          AS customer_phone,
    json_extract_path_text(s.user_details, 'emailId')                            AS customer_email,
    -- Payment: status and amount paid by the customer (relevant for UPGRADE swaps)
    json_extract_path_text(s.payment_details, 'status')                          AS payment_status,
    NULLIF(json_extract_path_text(s.payment_details, 'paid', 'totalAmount'),
           '')::FLOAT                                                             AS payment_total_amount,
    NULLIF(json_extract_path_text(s.payment_details,
                                   'payableAfterPaymentOffers', 'byCashPreTax'),
           '')::FLOAT                                                             AS differential_paid_pre_tax
  FROM order_management_systems_evolve.swaps s
  WHERE 1=1
  [[AND json_extract_path_text(s.user_details, 'displayId') = {{fur_id}}]]
  [[AND json_extract_path_text(s.user_details, 'contactNo') = {{Mobile_no}}]]
  [[AND display_id = {{display_Id}}]]
),

-- ─── 2. All swap products at item grain ──────────────────────────────────────
-- swap_items is the leaf-level entity: every swap_bundle and swap_composite_item
-- ultimately resolves to swap_items with individual item_ids.
-- Billing in Furbooks always happens at items.id level, never at bundle/composite level.
-- We carry swap_bundle_id and swap_composite_item_id as context columns.
all_swap_items AS (
  SELECT
    si.id                                                                         AS swap_item_id,
    si.swap_id,
    si.swap_pair_id,
    si.item_id,
    si.action                                                                     AS product_action,   -- SWAP_IN | SWAP_OUT
    si.state                                                                      AS swap_item_state,
    CASE
      WHEN si.swap_composite_item_id IS NOT NULL AND si.swap_bundle_id IS NOT NULL
        THEN 'BUNDLE_COMPOSITE_ITEM'                                               -- item inside a composite which is inside a bundle
      WHEN si.swap_bundle_id IS NOT NULL
        THEN 'BUNDLE_ITEM'                                                         -- item directly inside a bundle
      WHEN si.swap_composite_item_id IS NOT NULL
        THEN 'COMPOSITE_ITEM'                                                      -- item inside a standalone composite
      ELSE 'STANDALONE_ITEM'                                                       -- directly swapped item
    END                                                                           AS product_container_type,
    si.swap_bundle_id,
    si.swap_composite_item_id,
    si.pricing_details,
    si.original_tenure_start_date,
    si.original_tenure_end_date,
    si.cancelled_at                                                               AS product_cancelled_at
  FROM order_management_systems_evolve.swap_items si
  WHERE si.swap_id IN (SELECT swap_id FROM customer_swaps)
),

-- ─── 3. Enrich with swap_pair context ────────────────────────────────────────
-- swap_pair carries: tenure_type, transaction_mode (drives swap_type derivation),
-- and state lifecycle for this IN/OUT product group.
products_with_pair AS (
  SELECT
    asi.*,
    sp.tenure_type,
    sp.transaction_mode,
    sp.state                                                                      AS pair_state,
    sp.cancelled_at                                                               AS pair_cancelled_at,
    CASE
      WHEN sp.transaction_mode = 'FULL_PAYMENT'              THEN 'UPGRADE'
      WHEN sp.transaction_mode = 'FULL_CREDIT'               THEN 'DOWNGRADE'
      WHEN sp.transaction_mode = 'PARTIAL_PAYMENT_AND_CREDIT' THEN 'PARTIAL_UPGRADE'
      ELSE 'LIKE_FOR_LIKE'
    END                                                                           AS swap_type
  FROM all_swap_items asi
  LEFT JOIN order_management_systems_evolve.swap_pairs sp
    ON asi.swap_pair_id = sp.id
),

-- ─── 4. Join underlying items for product details and current tenure state ───
-- Pricing from swap_items.pricing_details (snapshotted at swap creation time).
-- Tenure from items.* (live / post-swap state).
product_details AS (
  SELECT
    pwp.*,
    i.name                                                                        AS item_name,
    i.state                                                                       AS item_state,
    i.tenure_in_months,
    i.charged_till_date,
    -- Pricing snapshot: what the customer was paying at swap time
    NULLIF(json_extract_path_text(pwp.pricing_details, 'basePrice'),
           '')::FLOAT                                                             AS monthly_rent,
    NULLIF(json_extract_path_text(pwp.pricing_details, 'postTaxPrice'),
           '')::FLOAT                                                             AS monthly_rent_with_tax,
    NULLIF(json_extract_path_text(pwp.pricing_details, 'taxDetails', 'cgstPercentage'),
           '')::FLOAT                                                             AS cgst_pct,
    NULLIF(json_extract_path_text(pwp.pricing_details, 'taxDetails', 'sgstPercentage'),
           '')::FLOAT                                                             AS sgst_pct,
    NULLIF(json_extract_path_text(pwp.pricing_details, 'taxDetails', 'igstPercentage'),
           '')::FLOAT                                                             AS igst_pct
  FROM products_with_pair pwp
  LEFT JOIN order_management_systems_evolve.items i
    ON pwp.item_id = i.id
),

-- ─── 5. Furbooks: first invoice cycle per SWAP_IN item ───────────────────────
-- ROW_NUMBER by start_date ASC gives the very first cycle billed after swap-in.
-- This shows what the customer will pay going forward.
item_first_cycle AS (
  SELECT item_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS item_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY start_date ASC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'ITEM'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT item_id FROM all_swap_items WHERE product_action = 'SWAP_IN'
      )
  ) t
  WHERE rn = 1
),

-- ─── 6. Furbooks: last invoice cycle per SWAP_OUT item ───────────────────────
-- ROW_NUMBER by end_date DESC gives the most recent cycle — i.e. what the
-- customer was paying before they swapped out this item.
item_last_cycle AS (
  SELECT item_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS item_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY end_date DESC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'ITEM'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT item_id FROM all_swap_items WHERE product_action = 'SWAP_OUT'
      )
  ) t
  WHERE rn = 1
),

-- ─── 7. All swap attachments for these swaps ─────────────────────────────────
-- swap_attachments carries action (SWAP_IN / SWAP_OUT) and per-attachment pricing.
-- Attachments are always linked at composite_item level; never directly under an item.
all_swap_attachments AS (
  SELECT
    sa.swap_id,
    sa.swap_pair_id,
    sa.attachment_id,
    sa.action                                                                     AS product_action,
    sa.state                                                                      AS entity_state,
    sa.pricing_details,
    a.name                                                                        AS entity_name,
    NULLIF(json_extract_path_text(sa.pricing_details, 'basePrice'),    '')::FLOAT AS monthly_rent,
    NULLIF(json_extract_path_text(sa.pricing_details, 'postTaxPrice'), '')::FLOAT AS monthly_rent_with_tax
  FROM order_management_systems_evolve.swap_attachments sa
  JOIN order_management_systems_evolve.attachments a
    ON a.id = sa.attachment_id
  WHERE sa.swap_id IN (SELECT swap_id FROM customer_swaps)
),

-- ─── 8. Furbooks: first invoice cycle per SWAP_IN attachment ─────────────────
attachment_first_cycle AS (
  SELECT attachment_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS attachment_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY start_date ASC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'ATTACHMENT'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT attachment_id FROM all_swap_attachments WHERE product_action = 'SWAP_IN'
      )
  ) t
  WHERE rn = 1
),

-- ─── 9. Furbooks: last invoice cycle per SWAP_OUT attachment ─────────────────
attachment_last_cycle AS (
  SELECT attachment_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS attachment_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY end_date DESC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'ATTACHMENT'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT attachment_id FROM all_swap_attachments WHERE product_action = 'SWAP_OUT'
      )
  ) t
  WHERE rn = 1
),

-- ─── 10. VAS linked to each swap item ────────────────────────────────────────
-- value_added_services.entity_id = items.id when entity_type = 'ITEM'.
-- Inherits product_action from the parent swap_item so SWAP_IN VAS gets first
-- cycle and SWAP_OUT VAS gets last cycle — mirrors the item billing picture.
-- Filters out CANCELLED / EXPIRED VAS to avoid ghost rows.
swap_vas AS (
  SELECT
    asi.swap_id,
    asi.swap_pair_id,
    asi.item_id,
    asi.product_action,
    vas.id                                                                        AS vas_id,
    vas.type                                                                      AS vas_type,
    vas.name                                                                      AS entity_name,
    vas.state                                                                     AS entity_state,
    NULLIF(json_extract_path_text(vas.pricing_details, 'basePrice'),    '')::FLOAT AS monthly_rent,
    NULLIF(json_extract_path_text(vas.pricing_details, 'postTaxPrice'), '')::FLOAT AS monthly_rent_with_tax
  FROM all_swap_items asi
  JOIN order_management_systems_evolve.value_added_services vas
    ON vas.entity_id   = asi.item_id
   AND vas.entity_type = 'ITEM'
  WHERE vas.state NOT IN ('CANCELLED', 'EXPIRED')
),

-- ─── 11. Furbooks: first invoice cycle per SWAP_IN VAS ───────────────────────
vas_first_cycle AS (
  SELECT vas_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS vas_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY start_date ASC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'VALUE_ADDED_SERVICE'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT vas_id FROM swap_vas WHERE product_action = 'SWAP_IN'
      )
  ) t
  WHERE rn = 1
),

-- ─── 12. Furbooks: last invoice cycle per SWAP_OUT VAS ───────────────────────
vas_last_cycle AS (
  SELECT vas_id, cycle_taxable, cycle_post_tax, start_date, end_date
  FROM (
    SELECT
      accountable_entity_id                                                        AS vas_id,
      NULLIF(json_extract_path_text(monetary_components, 'taxableAmount'), '')::FLOAT AS cycle_taxable,
      NULLIF(json_extract_path_text(monetary_components, 'postTaxAmount'), '')::FLOAT AS cycle_post_tax,
      start_date,
      end_date,
      ROW_NUMBER() OVER (PARTITION BY accountable_entity_id ORDER BY end_date DESC) AS rn
    FROM furbooks_evolve.invoice_cycles
    WHERE accountable_entity_type = 'VALUE_ADDED_SERVICE'
      AND deleted_at IS NULL
      AND state NOT IN ('CANCELLED')
      AND accountable_entity_id IN (
        SELECT vas_id FROM swap_vas WHERE product_action = 'SWAP_OUT'
      )
  ) t
  WHERE rn = 1
),

-- ─── 13. Refunds per swap ─────────────────────────────────────────────────────
-- Refunds linked to a SWAP action (e.g., upgrade cancelled → refund issued).
-- Aggregated at swap level; joined to each entity row for that swap.
swap_refunds AS (
  SELECT
    r.external_reference_id::BIGINT                                               AS swap_id,
    COUNT(*)                                                                      AS refund_count,
    SUM(NULLIF(json_extract_path_text(r.monetary_components, 'taxableAmount'),
               '')::FLOAT)                                                        AS refund_taxable_amount,
    SUM(NULLIF(json_extract_path_text(r.monetary_components, 'postTaxAmount'),
               '')::FLOAT)                                                        AS refund_post_tax_amount,
    MAX(r.state)                                                                  AS latest_refund_state,
    MAX(r.completed_at)                                                           AS last_refund_completed_at
  FROM furbooks_evolve.refunds r
  WHERE r.external_reference_type = 'SWAP'
    AND r.external_reference_id::BIGINT IN (SELECT swap_id FROM customer_swaps)
  GROUP BY r.external_reference_id::BIGINT
)

-- ─── FINAL SELECT: UNION ALL across ITEM / VAS / ATTACHMENT ──────────────────

-- Block 1: ITEM rows — one row per swap_item (SWAP_IN gets first cycle, SWAP_OUT gets last)
SELECT
  cs.fur_id,
  cs.customer_name,
  cs.swap_display_id,
  cs.swap_state,
  pd.swap_type,                                                                    -- UPGRADE | DOWNGRADE | PARTIAL_UPGRADE | LIKE_FOR_LIKE
  CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', cs.swap_created_at)                    AS swap_created_at_ist,
  'ITEM'                                                                          AS entity_type,
  pd.item_id                                                                      AS entity_id,
  pd.item_name                                                                    AS entity_name,
  pd.product_action,                                                               -- SWAP_IN | SWAP_OUT
  pd.item_state                                                                   AS entity_state,
  pd.original_tenure_start_date,
  pd.original_tenure_end_date,
  pd.charged_till_date,
  pd.monthly_rent,
  pd.monthly_rent_with_tax,
  COALESCE(ifc.cycle_taxable,   ilc.cycle_taxable,   0)                          AS cycle_taxable_amount,
  COALESCE(ifc.cycle_post_tax,  ilc.cycle_post_tax,  0)                          AS cycle_post_tax_amount,
  COALESCE(ifc.start_date,      ilc.start_date)                                  AS cycle_start_date,
  COALESCE(ifc.end_date,        ilc.end_date)                                    AS cycle_end_date,
  cs.payment_total_amount,
  cs.differential_paid_pre_tax,
  sr.latest_refund_state,
  COALESCE(sr.refund_post_tax_amount, 0)                                          AS refund_post_tax_amount
FROM product_details pd
JOIN customer_swaps cs
  ON pd.swap_id = cs.swap_id
LEFT JOIN item_first_cycle ifc
  ON pd.item_id = ifc.item_id AND pd.product_action = 'SWAP_IN'
LEFT JOIN item_last_cycle ilc
  ON pd.item_id = ilc.item_id AND pd.product_action = 'SWAP_OUT'
LEFT JOIN swap_refunds sr
  ON pd.swap_id = sr.swap_id

UNION ALL

-- Block 2: VAS rows — one row per VAS attached to each swap item
SELECT
  cs.fur_id,
  cs.customer_name,
  cs.swap_display_id,
  cs.swap_state,
  pd.swap_type,
  CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', cs.swap_created_at)                    AS swap_created_at_ist,
  'VAS'                                                                           AS entity_type,
  sv.vas_id                                                                       AS entity_id,
  sv.entity_name,
  sv.product_action,
  sv.entity_state,
  NULL                                                                            AS original_tenure_start_date,
  NULL                                                                            AS original_tenure_end_date,
  NULL                                                                            AS charged_till_date,
  sv.monthly_rent,
  sv.monthly_rent_with_tax,
  COALESCE(vfc.cycle_taxable,   vlc.cycle_taxable,   0)                          AS cycle_taxable_amount,
  COALESCE(vfc.cycle_post_tax,  vlc.cycle_post_tax,  0)                          AS cycle_post_tax_amount,
  COALESCE(vfc.start_date,      vlc.start_date)                                  AS cycle_start_date,
  COALESCE(vfc.end_date,        vlc.end_date)                                    AS cycle_end_date,
  cs.payment_total_amount,
  cs.differential_paid_pre_tax,
  sr.latest_refund_state,
  COALESCE(sr.refund_post_tax_amount, 0)                                          AS refund_post_tax_amount
FROM swap_vas sv
JOIN product_details pd
  ON sv.swap_id = pd.swap_id AND sv.item_id = pd.item_id AND sv.product_action = pd.product_action
JOIN customer_swaps cs
  ON sv.swap_id = cs.swap_id
LEFT JOIN vas_first_cycle vfc
  ON sv.vas_id = vfc.vas_id AND sv.product_action = 'SWAP_IN'
LEFT JOIN vas_last_cycle vlc
  ON sv.vas_id = vlc.vas_id AND sv.product_action = 'SWAP_OUT'
LEFT JOIN swap_refunds sr
  ON sv.swap_id = sr.swap_id

UNION ALL

-- Block 3: ATTACHMENT rows — one row per swap_attachment
SELECT
  cs.fur_id,
  cs.customer_name,
  cs.swap_display_id,
  cs.swap_state,
  sp.swap_type,
  CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', cs.swap_created_at)                    AS swap_created_at_ist,
  'ATTACHMENT'                                                                    AS entity_type,
  asa.attachment_id                                                               AS entity_id,
  asa.entity_name,
  asa.product_action,
  asa.entity_state,
  NULL                                                                            AS original_tenure_start_date,
  NULL                                                                            AS original_tenure_end_date,
  NULL                                                                            AS charged_till_date,
  asa.monthly_rent,
  asa.monthly_rent_with_tax,
  COALESCE(afc.cycle_taxable,   alc.cycle_taxable,   0)                          AS cycle_taxable_amount,
  COALESCE(afc.cycle_post_tax,  alc.cycle_post_tax,  0)                          AS cycle_post_tax_amount,
  COALESCE(afc.start_date,      alc.start_date)                                  AS cycle_start_date,
  COALESCE(afc.end_date,        alc.end_date)                                    AS cycle_end_date,
  cs.payment_total_amount,
  cs.differential_paid_pre_tax,
  sr.latest_refund_state,
  COALESCE(sr.refund_post_tax_amount, 0)                                          AS refund_post_tax_amount
FROM all_swap_attachments asa
JOIN customer_swaps cs
  ON asa.swap_id = cs.swap_id
-- derive swap_type from products_with_pair via swap_pair_id
LEFT JOIN (
  SELECT DISTINCT swap_id, swap_pair_id, swap_type FROM products_with_pair
) sp
  ON asa.swap_id = sp.swap_id AND asa.swap_pair_id = sp.swap_pair_id
LEFT JOIN attachment_first_cycle afc
  ON asa.attachment_id = afc.attachment_id AND asa.product_action = 'SWAP_IN'
LEFT JOIN attachment_last_cycle alc
  ON asa.attachment_id = alc.attachment_id AND asa.product_action = 'SWAP_OUT'
LEFT JOIN swap_refunds sr
  ON asa.swap_id = sr.swap_id

ORDER BY
  swap_created_at_ist DESC,
  swap_display_id,
  product_action,                                                                  -- SWAP_OUT before SWAP_IN for each pair
  entity_type,                                                                     -- ITEM → then its VAS/ATTACHMENT in same group
  entity_id
;
