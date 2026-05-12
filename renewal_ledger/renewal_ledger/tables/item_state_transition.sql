SELECT
    "analytics"."item_state_transition"."id" AS "id",
    "analytics"."item_state_transition"."entity_type" AS "entity_type",
    "analytics"."item_state_transition"."item_id" AS "item_id",
    "analytics"."item_state_transition"."from_state" AS "from_state",
    "analytics"."item_state_transition"."to_state" AS "to_state",
    "analytics"."item_state_transition"."snapshot" AS "snapshot",
    "analytics"."item_state_transition"."created_at" AS "created_at",
    "analytics"."item_state_transition"."tenures" AS "tenures",
    "analytics"."item_state_transition"."compositeitemid" AS "compositeitemid",
    "analytics"."item_state_transition"."code_1" AS "code_1",
    "analytics"."item_state_transition"."code_1_discount" AS "code_1_discount",
    "analytics"."item_state_transition"."code_2" AS "code_2",
    "analytics"."item_state_transition"."code_2_discount" AS "code_2_discount",
    "analytics"."item_state_transition"."code_3" AS "code_3",
    "analytics"."item_state_transition"."code_3_discount" AS "code_3_discount",
    "analytics"."item_state_transition"."code_4" AS "code_4",
    "analytics"."item_state_transition"."code_4_discount" AS "code_4_discount",
    "analytics"."item_state_transition"."pre_tax" AS "pre_tax",
    "analytics"."item_state_transition"."post_tax" AS "post_tax",
    "analytics"."item_state_transition"."updated_at" AS "updated_at",
    "analytics"."item_state_transition"."event_name" AS "event_name"
FROM
    "analytics"."item_state_transition"



SELECT
    "analytics"."attachment_state_transitions"."id" AS "id",
    "analytics"."attachment_state_transitions"."entity_type" AS "entity_type",
    "analytics"."attachment_state_transitions"."attachment_id" AS "attachment_id",
    "analytics"."attachment_state_transitions"."from_state" AS "from_state",
    "analytics"."attachment_state_transitions"."to_state" AS "to_state",
    "analytics"."attachment_state_transitions"."snapshot" AS "snapshot",
    "analytics"."attachment_state_transitions"."created_at" AS "created_at",
    "analytics"."attachment_state_transitions"."tenure" AS "tenure",
    "analytics"."attachment_state_transitions"."compositeitemid" AS "compositeitemid",
    "analytics"."attachment_state_transitions"."code_1" AS "code_1",
    "analytics"."attachment_state_transitions"."code_1_discount" AS "code_1_discount",
    "analytics"."attachment_state_transitions"."code_2" AS "code_2",
    "analytics"."attachment_state_transitions"."code_2_discount" AS "code_2_discount",
    "analytics"."attachment_state_transitions"."code_3" AS "code_3",
    "analytics"."attachment_state_transitions"."code_3_discount" AS "code_3_discount",
    "analytics"."attachment_state_transitions"."code_4" AS "code_4",
    "analytics"."attachment_state_transitions"."code_4_discount" AS "code_4_discount",
    "analytics"."attachment_state_transitions"."pre_tax" AS "pre_tax",
    "analytics"."attachment_state_transitions"."post_tax" AS "post_tax",
    "analytics"."attachment_state_transitions"."updated_at" AS "updated_at",
    "analytics"."attachment_state_transitions"."event_name" AS "event_name",
    "analytics"."attachment_state_transitions"."tenures" AS "tenures"
FROM
    "analytics"."attachment_state_transitions"



SELECT
    "analytics"."order_state_transition"."id" AS "id",
    "analytics"."order_state_transition"."entity_type" AS "entity_type",
    "analytics"."order_state_transition"."order_id" AS "order_id",
    "analytics"."order_state_transition"."from_state" AS "from_state",
    "analytics"."order_state_transition"."to_state" AS "to_state",
    "analytics"."order_state_transition"."snapshot" AS "snapshot",
    "analytics"."order_state_transition"."created_at" AS "created_at",
    "analytics"."order_state_transition"."tenures" AS "tenures",
    "analytics"."order_state_transition"."updated_at" AS "updated_at",
    "analytics"."order_state_transition"."event_name" AS "event_name"
FROM
    "analytics"."order_state_transition"
