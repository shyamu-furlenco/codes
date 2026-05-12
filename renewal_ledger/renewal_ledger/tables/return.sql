SELECT
  "order_management_systems_evolve"."returns"."id" AS "id",
  "order_management_systems_evolve"."returns"."vertical" AS "vertical",
  "order_management_systems_evolve"."returns"."state" AS "state",
  "order_management_systems_evolve"."returns"."user_details" AS "user_details",
  "order_management_systems_evolve"."returns"."snapshotted_pickup_address_id" AS "snapshotted_pickup_address_id",
  "order_management_systems_evolve"."returns"."source" AS "source",
  "order_management_systems_evolve"."returns"."placed_by" AS "placed_by",
  "order_management_systems_evolve"."returns"."display_id" AS "display_id",
  "order_management_systems_evolve"."returns"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."returns"."serviceability_master" AS "serviceability_master",
  "order_management_systems_evolve"."returns"."logistics_attributes_snapshot" AS "logistics_attributes_snapshot",
  "order_management_systems_evolve"."returns"."created_at" AS "created_at",
  "order_management_systems_evolve"."returns"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."returns"."is_marked_as_emergency" AS "is_marked_as_emergency",
  "order_management_systems_evolve"."returns"."is_migrated_for_evolve" AS "is_migrated_for_evolve",
  "order_management_systems_evolve"."returns"."migration_details" AS "migration_details",
  "order_management_systems_evolve"."returns"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."returns"."plan_id" AS "plan_id",
  "order_management_systems_evolve"."returns"."fc_configuration" AS "fc_configuration",
  "order_management_systems_evolve"."returns"."refund_request_id" AS "refund_request_id",
  "order_management_systems_evolve"."returns"."is_sfd_selected" AS "is_sfd_selected",
  "order_management_systems_evolve"."returns"."is_opted_for_early_fulfillment" AS "is_opted_for_early_fulfillment",
  "order_management_systems_evolve"."returns"."sfd_captured_at" AS "sfd_captured_at",
  "order_management_systems_evolve"."returns"."settlement_id" AS "settlement_id"
FROM
  "order_management_systems_evolve"."returns"
LIMIT
  1048575


  -- return_items

  SELECT
  "order_management_systems_evolve"."return_items"."id" AS "id",
  "order_management_systems_evolve"."return_items"."state" AS "state",
  "order_management_systems_evolve"."return_items"."item_id" AS "item_id",
  "order_management_systems_evolve"."return_items"."return_bundle_id" AS "return_bundle_id",
  "order_management_systems_evolve"."return_items"."return_id" AS "return_id",
  "order_management_systems_evolve"."return_items"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."return_items"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."return_items"."created_at" AS "created_at",
  "order_management_systems_evolve"."return_items"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."return_items"."return_composite_item_id" AS "return_composite_item_id",
  "order_management_systems_evolve"."return_items"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."return_items"."rent_to_purchase_pricing_quote" AS "rent_to_purchase_pricing_quote",
  "order_management_systems_evolve"."return_items"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."return_items"."is_migrated_for_evolve" AS "is_migrated_for_evolve",
  "order_management_systems_evolve"."return_items"."migration_details" AS "migration_details",
  "order_management_systems_evolve"."return_items"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."return_items"."settlement_details" AS "settlement_details"
FROM
  "order_management_systems_evolve"."return_items"
LIMIT
  1048575

  -- return_attachments

  SELECT
  "order_management_systems_evolve"."return_attachments"."id" AS "id",
  "order_management_systems_evolve"."return_attachments"."state" AS "state",
  "order_management_systems_evolve"."return_attachments"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."return_attachments"."return_composite_item_id" AS "return_composite_item_id",
  "order_management_systems_evolve"."return_attachments"."return_id" AS "return_id",
  "order_management_systems_evolve"."return_attachments"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."return_attachments"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."return_attachments"."created_at" AS "created_at",
  "order_management_systems_evolve"."return_attachments"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."return_attachments"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."return_attachments"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."return_attachments"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."return_attachments"."settlement_details" AS "settlement_details"
FROM
  "order_management_systems_evolve"."return_attachments"
LIMIT
  1048575