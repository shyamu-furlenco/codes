WITH co AS (SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED' GROUP BY user_id HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01' AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'), it AS (SELECT i.id AS item_id FROM furlenco_silver.order_management_systems_evolve.items i LEFT SEMI JOIN co ON co.user_id = i.user_id WHERE i.vertical = 'FURLENCO_RENTAL' AND least(i.delivery_date, i.activation_date) IS NOT NULL), ri AS (SELECT r.id AS return_item_id, r.item_id FROM furlenco_silver.order_management_systems_evolve.return_items r JOIN it ON it.item_id = r.item_id)
SELECT ri.return_item_id, ri.item_id,
       CAST(MIN(CASE WHEN st.to_state = 'PENDING' THEN st.created_at END) AS STRING) AS placed_at,
       CAST(MIN(CASE WHEN st.to_state = 'CANCELLED' THEN st.created_at END) AS STRING) AS cancelled_at,
       CAST(MIN(CASE WHEN st.to_state = 'COMPLETED' THEN st.created_at END) AS STRING) AS completed_at
FROM ri LEFT JOIN furlenco_silver.order_management_systems_evolve.state_transitions st
  ON st.entity_id = ri.return_item_id AND st.entity_type = 'RETURN_ITEM' AND st.created_at >= '2026-06-01'
GROUP BY ri.return_item_id, ri.item_id
