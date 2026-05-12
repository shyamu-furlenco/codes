SELECT
    "segmentation_evolve"."segments"."id" AS "id",
    "segmentation_evolve"."segments"."created_at" AS "created_at",
    "segmentation_evolve"."segments"."updated_at" AS "updated_at",
    "segmentation_evolve"."segments"."deleted_at" AS "deleted_at",
    "segmentation_evolve"."segments"."name" AS "name",
    "segmentation_evolve"."segments"."segment_type" AS "segment_type",
    "segmentation_evolve"."segments"."entity" AS "entity",
    "segmentation_evolve"."segments"."updated_by" AS "updated_by",
    "segmentation_evolve"."segments"."created_by" AS "created_by"
FROM
    "segmentation_evolve"."segments"
        LIMIT
    1048575


SELECT
    "segmentation_evolve"."segment_sources"."id" AS "id",
    "segmentation_evolve"."segment_sources"."created_at" AS "created_at",
    "segmentation_evolve"."segment_sources"."updated_at" AS "updated_at",
    "segmentation_evolve"."segment_sources"."deleted_at" AS "deleted_at",
    "segmentation_evolve"."segment_sources"."data" AS "data",
    "segmentation_evolve"."segment_sources"."type" AS "type",
    "segmentation_evolve"."segment_sources"."source_entity" AS "source_entity",
    "segmentation_evolve"."segment_sources"."source_entity_id" AS "source_entity_id"
FROM
    "segmentation_evolve"."segment_sources"
        LIMIT
    1048575


SELECT
    "segmentation_evolve"."segment_users"."id" AS "id",
    "segmentation_evolve"."segment_users"."created_at" AS "created_at",
    "segmentation_evolve"."segment_users"."updated_at" AS "updated_at",
    "segmentation_evolve"."segment_users"."deleted_at" AS "deleted_at",
    "segmentation_evolve"."segment_users"."segment_id" AS "segment_id",
    "segmentation_evolve"."segment_users"."segment_source_id" AS "segment_source_id",
    "segmentation_evolve"."segment_users"."segment_delete_id" AS "segment_delete_id",
    "segmentation_evolve"."segment_users"."user_id" AS "user_id",
    "segmentation_evolve"."segment_users"."created_by" AS "created_by",
    "segmentation_evolve"."segment_users"."updated_by" AS "updated_by",
    "segmentation_evolve"."segment_users"."reference_id" AS "reference_id",
    "segmentation_evolve"."segment_users"."reference_entity" AS "reference_entity"
FROM
    "segmentation_evolve"."segment_users"
        LIMIT
    1048575