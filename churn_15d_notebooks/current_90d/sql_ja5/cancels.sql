WITH co AS (
  SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items
  WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'
  GROUP BY user_id
  HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01'
     AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'
), o AS (
  SELECT o.id FROM furlenco_silver.order_management_systems_evolve.orders o JOIN co ON co.user_id = o.user_id
  WHERE o.vertical = 'FURLENCO_RENTAL' AND o.created_at >= '2026-04-01'
), it AS (
  SELECT i.id, i.order_id, i.state FROM furlenco_silver.order_management_systems_evolve.items i JOIN o ON o.id = i.order_id
  WHERE i.vertical = 'FURLENCO_RENTAL'
)
SELECT 'ORDER' AS kind, st.entity_id AS id, st.entity_id AS order_id, CAST(MIN(st.created_at) AS STRING) AS cancelled_at, CAST(NULL AS STRING) AS item_state
FROM furlenco_silver.order_management_systems_evolve.state_transitions st JOIN o ON o.id = st.entity_id
WHERE st.entity_type = 'ORDER' AND st.to_state = 'CANCELLED' AND st.created_at >= '2026-04-01'
GROUP BY st.entity_id
UNION ALL
SELECT 'ITEM', it.id, it.order_id, CAST(MIN(st.created_at) AS STRING), MAX(it.state)
FROM it LEFT JOIN furlenco_silver.order_management_systems_evolve.state_transitions st
  ON st.entity_type = 'ITEM' AND st.entity_id = it.id AND st.to_state = 'CANCELLED' AND st.created_at >= '2026-04-01'
GROUP BY it.id, it.order_id
