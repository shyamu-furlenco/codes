SELECT
  "order_management_systems_evolve"."replacements"."id" AS "id",
  "order_management_systems_evolve"."replacements"."display_id" AS "display_id",
  "order_management_systems_evolve"."replacements"."vertical" AS "vertical",
  "order_management_systems_evolve"."replacements"."state" AS "state",
  "order_management_systems_evolve"."replacements"."item_id" AS "item_id",
  "order_management_systems_evolve"."replacements"."sla_in_days" AS "sla_in_days",
  "order_management_systems_evolve"."replacements"."media_urls" AS "media_urls",
  "order_management_systems_evolve"."replacements"."user_details" AS "user_details",
  "order_management_systems_evolve"."replacements"."snapshotted_address_id" AS "snapshotted_address_id",
  "order_management_systems_evolve"."replacements"."availability_details_snapshot" AS "availability_details_snapshot",
  "order_management_systems_evolve"."replacements"."logistics_attributes_snapshot" AS "logistics_attributes_snapshot",
  "order_management_systems_evolve"."replacements"."serviceability_master" AS "serviceability_master",
  "order_management_systems_evolve"."replacements"."source" AS "source",
  "order_management_systems_evolve"."replacements"."service_deficiency_in_days" AS "service_deficiency_in_days",
  "order_management_systems_evolve"."replacements"."fulfilled_at" AS "fulfilled_at",
  "order_management_systems_evolve"."replacements"."created_by" AS "created_by",
  "order_management_systems_evolve"."replacements"."created_at" AS "created_at",
  "order_management_systems_evolve"."replacements"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."replacements"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."replacements"."enrichments" AS "enrichments",
  "order_management_systems_evolve"."replacements"."plan_id" AS "plan_id",
  "order_management_systems_evolve"."replacements"."is_sfd_selected" AS "is_sfd_selected",
  "order_management_systems_evolve"."replacements"."is_opted_for_early_fulfillment" AS "is_opted_for_early_fulfillment",
  "order_management_systems_evolve"."replacements"."sfd_captured_at" AS "sfd_captured_at"
FROM
  "order_management_systems_evolve"."replacements"
LIMIT
  1048575


  -- replacement_items 
  SELECT
  "order_management_systems_evolve"."replacement_items"."id" AS "id",
  "order_management_systems_evolve"."replacement_items"."replacement_id" AS "replacement_id",
  "order_management_systems_evolve"."replacement_items"."logistics_type" AS "logistics_type",
  "order_management_systems_evolve"."replacement_items"."state" AS "state",
  "order_management_systems_evolve"."replacement_items"."item_id" AS "item_id",
  "order_management_systems_evolve"."replacement_items"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."replacement_items"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."replacement_items"."availability_details_snapshot" AS "availability_details_snapshot",
  "order_management_systems_evolve"."replacement_items"."created_at" AS "created_at",
  "order_management_systems_evolve"."replacement_items"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."replacement_items"."stock_commitment_id" AS "stock_commitment_id",
  "order_management_systems_evolve"."replacement_items"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."replacement_items"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."replacement_items"."selected_fulfillment_date" AS "selected_fulfillment_date"
FROM
  "order_management_systems_evolve"."replacement_items"
LIMIT
  1048575

  --replacement_attachments

  SELECT
  "order_management_systems_evolve"."replacement_attachments"."id" AS "id",
  "order_management_systems_evolve"."replacement_attachments"."replacement_id" AS "replacement_id",
  "order_management_systems_evolve"."replacement_attachments"."logistics_type" AS "logistics_type",
  "order_management_systems_evolve"."replacement_attachments"."state" AS "state",
  "order_management_systems_evolve"."replacement_attachments"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."replacement_attachments"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."replacement_attachments"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."replacement_attachments"."availability_details_snapshot" AS "availability_details_snapshot",
  "order_management_systems_evolve"."replacement_attachments"."created_at" AS "created_at",
  "order_management_systems_evolve"."replacement_attachments"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."replacement_attachments"."stock_commitment_id" AS "stock_commitment_id",
  "order_management_systems_evolve"."replacement_attachments"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."replacement_attachments"."fulfillment_date" AS "fulfillment_date",
  "order_management_systems_evolve"."replacement_attachments"."selected_fulfillment_date" AS "selected_fulfillment_date"
FROM
  "order_management_systems_evolve"."replacement_attachments"
LIMIT
  1048575