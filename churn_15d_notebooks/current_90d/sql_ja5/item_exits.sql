WITH co AS (SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED' GROUP BY user_id HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01' AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'), it AS (SELECT i.id AS item_id FROM furlenco_silver.order_management_systems_evolve.items i LEFT SEMI JOIN co ON co.user_id = i.user_id WHERE i.vertical = 'FURLENCO_RENTAL' AND least(i.delivery_date, i.activation_date) IS NOT NULL)
SELECT st.entity_id AS item_id, st.from_state, st.to_state, CAST(st.created_at AS STRING) AS at
FROM furlenco_silver.order_management_systems_evolve.state_transitions st JOIN it ON it.item_id = st.entity_id
WHERE st.entity_type = 'ITEM' AND st.created_at >= '2026-06-01'
  AND (st.to_state IN ('PICKED_UP','SWAPPED','PURCHASED','RELOCATED','CANCELLED') OR st.from_state IN ('PICKED_UP','SWAPPED','PURCHASED','RELOCATED','CANCELLED'))
