SELECT
  "order_management_systems_evolve"."renewals"."id" AS "id",
  "order_management_systems_evolve"."renewals"."renewal_transaction_id" AS "renewal_transaction_id",
  "order_management_systems_evolve"."renewals"."vertical" AS "vertical",
  "order_management_systems_evolve"."renewals"."type" AS "type",
  "order_management_systems_evolve"."renewals"."entity_type" AS "entity_type",
  "order_management_systems_evolve"."renewals"."entity_id" AS "entity_id",
  "order_management_systems_evolve"."renewals"."state" AS "state",
  "order_management_systems_evolve"."renewals"."cancellable_until" AS "cancellable_until",
  "order_management_systems_evolve"."renewals"."applicable_on" AS "applicable_on",
  "order_management_systems_evolve"."renewals"."applied_on" AS "applied_on",
  "order_management_systems_evolve"."renewals"."payment_details" AS "payment_details",
  "order_management_systems_evolve"."renewals"."pricing_details" AS "pricing_details",
  "order_management_systems_evolve"."renewals"."catalog_plan_snapshot" AS "catalog_plan_snapshot",
  "order_management_systems_evolve"."renewals"."offers_snapshot" AS "offers_snapshot",
  "order_management_systems_evolve"."renewals"."tenure_in_months" AS "tenure_in_months",
  "order_management_systems_evolve"."renewals"."created_at" AS "created_at",
  "order_management_systems_evolve"."renewals"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."renewals"."display_id" AS "display_id"
FROM
  "order_management_systems_evolve"."renewals"
LIMIT
  1048575