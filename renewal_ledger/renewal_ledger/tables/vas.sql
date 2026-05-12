SELECT
  "order_management_systems_evolve"."value_added_services"."id" AS "id",
  "order_management_systems_evolve"."value_added_services"."entity_type" AS "entity_type",
  "order_management_systems_evolve"."value_added_services"."entity_id" AS "entity_id",
  "order_management_systems_evolve"."value_added_services"."user_action_type" AS "user_action_type",
  "order_management_systems_evolve"."value_added_services"."user_action_id" AS "user_action_id",
  "order_management_systems_evolve"."value_added_services"."state" AS "state",
  "order_management_systems_evolve"."value_added_services"."name" AS "name",
  "order_management_systems_evolve"."value_added_services"."type" AS "type",
  "order_management_systems_evolve"."value_added_services"."policy" AS "policy",
  "order_management_systems_evolve"."value_added_services"."pricing_details" AS "pricing_details",
  "order_management_systems_evolve"."value_added_services"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."value_added_services"."start_date" AS "start_date",
  "order_management_systems_evolve"."value_added_services"."end_date" AS "end_date",
  "order_management_systems_evolve"."value_added_services"."hsn_code" AS "hsn_code",
  "order_management_systems_evolve"."value_added_services"."catalog_value_added_service_id" AS "catalog_value_added_service_id",
  "order_management_systems_evolve"."value_added_services"."created_at" AS "created_at",
  "order_management_systems_evolve"."value_added_services"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."value_added_services"."is_migrated_for_evolve" AS "is_migrated_for_evolve",
  "order_management_systems_evolve"."value_added_services"."migration_details" AS "migration_details",
  "order_management_systems_evolve"."value_added_services"."offers_snapshot" AS "offers_snapshot"
FROM
  "order_management_systems_evolve"."value_added_services"
LIMIT
  1048575


--1) vas_type 
--   AC_INSTALLATION_CHARGE
-- DELIVERY_CHARGE
-- FLEXI_CANCELLATION
-- FURLENCO_CARE_PROGRAM
-- REACTIVE_SWAP_FEE
-- UNLMTD_FLEXI_CANCELLATION
-- UNLMTD_FURLENCO_CARE_PROGRAM
-- UNLMTD_SWAP

--2) entity_type 
-- ATTACHMENT
-- BUNDLE
-- COMPOSITE_ITEM
-- ITEM
-- PLAN

-- 3) Usert_action_type
-- CART_CHECKOUT
-- RENEWAL_TRANSACTION
-- SWAP