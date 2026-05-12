-- We call this as ttto 

SELECT
  "order_management_systems_evolve"."rent_to_purchase_orders"."id" AS "id",
  "order_management_systems_evolve"."rent_to_purchase_orders"."vertical" AS "vertical",
  "order_management_systems_evolve"."rent_to_purchase_orders"."user_details" AS "user_details",
  "order_management_systems_evolve"."rent_to_purchase_orders"."state" AS "state",
  "order_management_systems_evolve"."rent_to_purchase_orders"."source" AS "source",
  "order_management_systems_evolve"."rent_to_purchase_orders"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."rent_to_purchase_orders"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."rent_to_purchase_orders"."payment_id" AS "payment_id",
  "order_management_systems_evolve"."rent_to_purchase_orders"."placed_by" AS "placed_by",
  "order_management_systems_evolve"."rent_to_purchase_orders"."created_at" AS "created_at",
  "order_management_systems_evolve"."rent_to_purchase_orders"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."rent_to_purchase_orders"."order_type" AS "order_type"
FROM
  "order_management_systems_evolve"."rent_to_purchase_orders"
LIMIT
  1048575


  -- rent_to_purchase_order_items


  SELECT
  "order_management_systems_evolve"."rent_to_purchase_items"."id" AS "id",
  "order_management_systems_evolve"."rent_to_purchase_items"."item_id" AS "item_id",
  "order_management_systems_evolve"."rent_to_purchase_items"."rent_to_purchase_order_id" AS "rent_to_purchase_order_id",
  "order_management_systems_evolve"."rent_to_purchase_items"."rent_to_purchase_bundle_id" AS "rent_to_purchase_bundle_id",
  "order_management_systems_evolve"."rent_to_purchase_items"."rent_to_purchase_composite_item_id" AS "rent_to_purchase_composite_item_id",
  "order_management_systems_evolve"."rent_to_purchase_items"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."rent_to_purchase_items"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."rent_to_purchase_items"."pricing_details" AS "pricing_details"
FROM
  "order_management_systems_evolve"."rent_to_purchase_items"
LIMIT
  1048575
 

  -- rent_to_purchase_attachments

   SELECT
  "order_management_systems_evolve"."rent_to_purchase_attachments"."id" AS "id",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."rent_to_purchase_order_id" AS "rent_to_purchase_order_id",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."rent_to_purchase_composite_item_id" AS "rent_to_purchase_composite_item_id",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."rent_to_purchase_attachments"."pricing_details" AS "pricing_details"
FROM
  "order_management_systems_evolve"."rent_to_purchase_attachments"
LIMIT
  1048575
