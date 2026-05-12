-- swaps
SELECT
  "order_management_systems_evolve"."swaps"."id" AS "id",
  "order_management_systems_evolve"."swaps"."vertical" AS "vertical",
  "order_management_systems_evolve"."swaps"."state" AS "state",
  "order_management_systems_evolve"."swaps"."display_id" AS "display_id",
  "order_management_systems_evolve"."swaps"."user_id" AS "user_id",
  "order_management_systems_evolve"."swaps"."payment_id" AS "payment_id",
  "order_management_systems_evolve"."swaps"."user_details" AS "user_details",
  "order_management_systems_evolve"."swaps"."cart_id" AS "cart_id",
  "order_management_systems_evolve"."swaps"."snapshotted_billing_address_id" AS "snapshotted_billing_address_id",
  "order_management_systems_evolve"."swaps"."source" AS "source",
  "order_management_systems_evolve"."swaps"."placed_by" AS "placed_by",
  "order_management_systems_evolve"."swaps"."is_sfd_selected" AS "is_sfd_selected",
  "order_management_systems_evolve"."swaps"."sfd_captured_at" AS "sfd_captured_at",
  "order_management_systems_evolve"."swaps"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."swaps"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."swaps"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."swaps"."serviceability_master" AS "serviceability_master",
  "order_management_systems_evolve"."swaps"."logistics_attributes_snapshot" AS "logistics_attributes_snapshot",
  "order_management_systems_evolve"."swaps"."fc_configuration" AS "fc_configuration",
  "order_management_systems_evolve"."swaps"."created_at" AS "created_at",
  "order_management_systems_evolve"."swaps"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."swaps"."created_by" AS "created_by",
  "order_management_systems_evolve"."swaps"."updated_by" AS "updated_by",
  "order_management_systems_evolve"."swaps"."payment_attempts_count" AS "payment_attempts_count",
  "order_management_systems_evolve"."swaps"."is_opted_for_early_fulfillment" AS "is_opted_for_early_fulfillment",
  "order_management_systems_evolve"."swaps"."cart_payment_breakup" AS "cart_payment_breakup",
  "order_management_systems_evolve"."swaps"."cancelled_at" AS "cancelled_at",
  "order_management_systems_evolve"."swaps"."cancelled_by" AS "cancelled_by"
FROM
  "order_management_systems_evolve"."swaps"
LIMIT
  1048575


-- swap_items 
SELECT
  "order_management_systems_evolve"."swap_items"."id" AS "id",
  "order_management_systems_evolve"."swap_items"."item_id" AS "item_id",
  "order_management_systems_evolve"."swap_items"."rented_product_id" AS "rented_product_id",
  "order_management_systems_evolve"."swap_items"."state" AS "state",
  "order_management_systems_evolve"."swap_items"."action" AS "action",
  "order_management_systems_evolve"."swap_items"."swap_id" AS "swap_id",
  "order_management_systems_evolve"."swap_items"."swap_pair_id" AS "swap_pair_id",
  "order_management_systems_evolve"."swap_items"."swap_bundle_id" AS "swap_bundle_id",
  "order_management_systems_evolve"."swap_items"."swap_composite_item_id" AS "swap_composite_item_id",
  "order_management_systems_evolve"."swap_items"."pricing_details" AS "pricing_details",
  "order_management_systems_evolve"."swap_items"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."swap_items"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."swap_items"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."swap_items"."stock_commitment_id" AS "stock_commitment_id",
  "order_management_systems_evolve"."swap_items"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."swap_items"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."swap_items"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."swap_items"."created_at" AS "created_at",
  "order_management_systems_evolve"."swap_items"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."swap_items"."cancelled_at" AS "cancelled_at",
  "order_management_systems_evolve"."swap_items"."cancelled_by" AS "cancelled_by",
  "order_management_systems_evolve"."swap_items"."original_tenure_start_date" AS "original_tenure_start_date",
  "order_management_systems_evolve"."swap_items"."original_tenure_end_date" AS "original_tenure_end_date"
FROM
  "order_management_systems_evolve"."swap_items"
WHERE
  "order_management_systems_evolve"."swap_items"."swap_id" = 26
LIMIT
  1048575



  -- swap_items 


  SELECT
  "order_management_systems_evolve"."swap_attachments"."id" AS "id",
  "order_management_systems_evolve"."swap_attachments"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."swap_attachments"."rented_product_id" AS "rented_product_id",
  "order_management_systems_evolve"."swap_attachments"."state" AS "state",
  "order_management_systems_evolve"."swap_attachments"."action" AS "action",
  "order_management_systems_evolve"."swap_attachments"."swap_id" AS "swap_id",
  "order_management_systems_evolve"."swap_attachments"."swap_pair_id" AS "swap_pair_id",
  "order_management_systems_evolve"."swap_attachments"."swap_composite_item_id" AS "swap_composite_item_id",
  "order_management_systems_evolve"."swap_attachments"."pricing_details" AS "pricing_details",
  "order_management_systems_evolve"."swap_attachments"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."swap_attachments"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."swap_attachments"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."swap_attachments"."stock_commitment_id" AS "stock_commitment_id",
  "order_management_systems_evolve"."swap_attachments"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."swap_attachments"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."swap_attachments"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."swap_attachments"."created_at" AS "created_at",
  "order_management_systems_evolve"."swap_attachments"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."swap_attachments"."cancelled_at" AS "cancelled_at",
  "order_management_systems_evolve"."swap_attachments"."cancelled_by" AS "cancelled_by",
  "order_management_systems_evolve"."swap_attachments"."original_tenure_start_date" AS "original_tenure_start_date",
  "order_management_systems_evolve"."swap_attachments"."original_tenure_end_date" AS "original_tenure_end_date"
FROM
  "order_management_systems_evolve"."swap_attachments"
LIMIT
  1048575