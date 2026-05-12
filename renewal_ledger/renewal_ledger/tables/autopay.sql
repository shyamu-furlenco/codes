SELECT
  "gringotts_evolve"."autopay_mandates"."id" AS "id",
  "gringotts_evolve"."autopay_mandates"."user_id" AS "user_id",
  "gringotts_evolve"."autopay_mandates"."customer_identifier" AS "customer_identifier",
  "gringotts_evolve"."autopay_mandates"."payment_id" AS "payment_id",
  "gringotts_evolve"."autopay_mandates"."status" AS "status",
  "gringotts_evolve"."autopay_mandates"."status_updated_at" AS "status_updated_at",
  "gringotts_evolve"."autopay_mandates"."instrument_type" AS "instrument_type",
  "gringotts_evolve"."autopay_mandates"."instrument_provider" AS "instrument_provider",
  "gringotts_evolve"."autopay_mandates"."failure_streak" AS "failure_streak",
  "gringotts_evolve"."autopay_mandates"."deactivation_agent" AS "deactivation_agent",
  "gringotts_evolve"."autopay_mandates"."deactivation_medium" AS "deactivation_medium",
  "gringotts_evolve"."autopay_mandates"."deactivated_at" AS "deactivated_at",
  "gringotts_evolve"."autopay_mandates"."created_at" AS "created_at",
  "gringotts_evolve"."autopay_mandates"."updated_at" AS "updated_at",
  "gringotts_evolve"."autopay_mandates"."metadata" AS "metadata",
  "gringotts_evolve"."autopay_mandates"."deactivated_by" AS "deactivated_by",
  "gringotts_evolve"."autopay_mandates"."expiry" AS "expiry",
  "gringotts_evolve"."autopay_mandates"."source" AS "source",
  "gringotts_evolve"."autopay_mandates"."activation_medium" AS "activation_medium",
  "gringotts_evolve"."autopay_mandates"."activation_medium_version" AS "activation_medium_version"
FROM
  "gringotts_evolve"."autopay_mandates"
LIMIT
  1048575