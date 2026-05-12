SELECT
    "order_management_systems_evolve"."plans"."id" AS "id",
    "order_management_systems_evolve"."plans"."name" AS "name",
    "order_management_systems_evolve"."plans"."user_id" AS "user_id",
    "order_management_systems_evolve"."plans"."display_id" AS "display_id",
    "order_management_systems_evolve"."plans"."delivery_address_id" AS "delivery_address_id",
    "order_management_systems_evolve"."plans"."state" AS "state",
    "order_management_systems_evolve"."plans"."catalog_plan_snapshot" AS "catalog_plan_snapshot",
    "order_management_systems_evolve"."plans"."pricing_details" AS "pricing_details",
    "order_management_systems_evolve"."plans"."created_at" AS "created_at",
    "order_management_systems_evolve"."plans"."updated_at" AS "updated_at",
    "order_management_systems_evolve"."plans"."payment_details" AS "payment_details",
    "order_management_systems_evolve"."plans"."tenure_start_date" AS "tenure_start_date",
    "order_management_systems_evolve"."plans"."tenure_end_date" AS "tenure_end_date",
    "order_management_systems_evolve"."plans"."charged_till_date" AS "charged_till_date",
    "order_management_systems_evolve"."plans"."user_details" AS "user_details",
    "order_management_systems_evolve"."plans"."snapshotted_delivery_address_id" AS "snapshotted_delivery_address_id",
    "order_management_systems_evolve"."plans"."refund_hold_back_period_in_minutes" AS "refund_hold_back_period_in_minutes",
    "order_management_systems_evolve"."plans"."tenure_in_months" AS "tenure_in_months",
    "order_management_systems_evolve"."plans"."offers_snapshot" AS "offers_snapshot",
    "order_management_systems_evolve"."plans"."renewal_pricing_details" AS "renewal_pricing_details",
    "order_management_systems_evolve"."plans"."renewal_payment_details" AS "renewal_payment_details",
    "order_management_systems_evolve"."plans"."renewal_offers_snapshot" AS "renewal_offers_snapshot",
    "order_management_systems_evolve"."plans"."damage_waiver_policy" AS "damage_waiver_policy",
    "order_management_systems_evolve"."plans"."cancellation_refund_policy" AS "cancellation_refund_policy",
    "order_management_systems_evolve"."plans"."activation_date" AS "activation_date",
    "order_management_systems_evolve"."plans"."lenco_unlmtd_plan_references" AS "lenco_unlmtd_plan_references",
    "order_management_systems_evolve"."plans"."hsn_code" AS "hsn_code",
    "order_management_systems_evolve"."plans"."snapshotted_billing_address_id" AS "snapshotted_billing_address_id",
    "order_management_systems_evolve"."plans"."is_migrated_for_evolve" AS "is_migrated_for_evolve",
    "order_management_systems_evolve"."plans"."migration_details" AS "migration_details",
    "order_management_systems_evolve"."plans"."curation_phase_in_days" AS "curation_phase_in_days",
    "order_management_systems_evolve"."plans"."renewal_overdue_cycle_start_date" AS "renewal_overdue_cycle_start_date",
    "order_management_systems_evolve"."plans"."renewal_overdue_cycle_end_date" AS "renewal_overdue_cycle_end_date",
    "order_management_systems_evolve"."plans"."current_pricing_details" AS "current_pricing_details",
    "order_management_systems_evolve"."plans"."min_tenure_penalty_policy" AS "min_tenure_penalty_policy",
    "order_management_systems_evolve"."plans"."months_since_renewal_overdue" AS "months_since_renewal_overdue",
    "order_management_systems_evolve"."plans"."manually_marked_as_npa" AS "manually_marked_as_npa",
    "order_management_systems_evolve"."plans"."currently_npa" AS "currently_npa"
FROM
    "order_management_systems_evolve"."plans"
        LIMIT
    1048575



SELECT
  "order_management_systems_evolve"."plan_cancellations"."id" AS "id",
  "order_management_systems_evolve"."plan_cancellations"."user_details" AS "user_details",
  "order_management_systems_evolve"."plan_cancellations"."snapshotted_pickup_address_id" AS "snapshotted_pickup_address_id",
  "order_management_systems_evolve"."plan_cancellations"."plan_id" AS "plan_id",
  "order_management_systems_evolve"."plan_cancellations"."state" AS "state",
  "order_management_systems_evolve"."plan_cancellations"."source" AS "source",
  "order_management_systems_evolve"."plan_cancellations"."placed_by" AS "placed_by",
  "order_management_systems_evolve"."plan_cancellations"."serviceability_master" AS "serviceability_master",
  "order_management_systems_evolve"."plan_cancellations"."logistics_attributes_snapshot" AS "logistics_attributes_snapshot",
  "order_management_systems_evolve"."plan_cancellations"."created_at" AS "created_at",
  "order_management_systems_evolve"."plan_cancellations"."updated_at" AS "updated_at",
  "order_management_systems_evolve"."plan_cancellations"."selected_fulfillment_date" AS "selected_fulfillment_date",
  "order_management_systems_evolve"."plan_cancellations"."is_marked_as_emergency" AS "is_marked_as_emergency",
  "order_management_systems_evolve"."plan_cancellations"."fc_configuration" AS "fc_configuration",
  "order_management_systems_evolve"."plan_cancellations"."user_id" AS "user_id",
  "order_management_systems_evolve"."plan_cancellations"."display_id" AS "display_id",
  "order_management_systems_evolve"."plan_cancellations"."refund_request_id" AS "refund_request_id",
  "order_management_systems_evolve"."plan_cancellations"."is_sfd_selected" AS "is_sfd_selected",
  "order_management_systems_evolve"."plan_cancellations"."is_opted_for_early_fulfillment" AS "is_opted_for_early_fulfillment",
  "order_management_systems_evolve"."plan_cancellations"."sfd_captured_at" AS "sfd_captured_at",
  "order_management_systems_evolve"."plan_cancellations"."settlement_details" AS "settlement_details",
  "order_management_systems_evolve"."plan_cancellations"."settlement_id" AS "settlement_id"
FROM
  "order_management_systems_evolve"."plan_cancellations"
LIMIT
  1048575

  -- plan_cancellation_items
  SELECT
  "order_management_systems_evolve"."plan_cancellation_items"."id" AS "id",
  "order_management_systems_evolve"."plan_cancellation_items"."state" AS "state",
  "order_management_systems_evolve"."plan_cancellation_items"."plan_cancellation_id" AS "plan_cancellation_id",
  "order_management_systems_evolve"."plan_cancellation_items"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."plan_cancellation_items"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."plan_cancellation_items"."item_id" AS "item_id",
  "order_management_systems_evolve"."plan_cancellation_items"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."plan_cancellation_items"."selected_fulfillment_date" AS "selected_fulfillment_date"
FROM
  "order_management_systems_evolve"."plan_cancellation_items"
LIMIT
  1048575

  -- plan_cancellation_attachments

  SELECT
  "order_management_systems_evolve"."plan_cancellation_attachments"."id" AS "id",
  "order_management_systems_evolve"."plan_cancellation_attachments"."state" AS "state",
  "order_management_systems_evolve"."plan_cancellation_attachments"."plan_cancellation_id" AS "plan_cancellation_id",
  "order_management_systems_evolve"."plan_cancellation_attachments"."capacity_commitment_id" AS "capacity_commitment_id",
  "order_management_systems_evolve"."plan_cancellation_attachments"."fulfillment_id" AS "fulfillment_id",
  "order_management_systems_evolve"."plan_cancellation_attachments"."attachment_id" AS "attachment_id",
  "order_management_systems_evolve"."plan_cancellation_attachments"."promise_date_details" AS "promise_date_details",
  "order_management_systems_evolve"."plan_cancellation_attachments"."selected_fulfillment_date" AS "selected_fulfillment_date"
FROM
  "order_management_systems_evolve"."plan_cancellation_attachments"
LIMIT
  1048575