WITH co AS (SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED' GROUP BY user_id HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01' AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'), it AS (
  SELECT i.id AS item_id, i.user_id, CAST(least(i.delivery_date, i.activation_date) AS STRING) AS started
  FROM furlenco_silver.order_management_systems_evolve.items i LEFT SEMI JOIN co ON co.user_id = i.user_id
  WHERE i.vertical = 'FURLENCO_RENTAL' AND least(i.delivery_date, i.activation_date) IS NOT NULL
), ri AS (
  SELECT r.id AS return_item_id, r.item_id, CAST(r.created_at AS STRING) AS requested_at
  FROM furlenco_silver.order_management_systems_evolve.return_items r JOIN it ON it.item_id = r.item_id
), rc AS (
  SELECT st.entity_id, CAST(MIN(st.created_at) AS STRING) AS cancelled_at
  FROM furlenco_silver.order_management_systems_evolve.state_transitions st JOIN ri ON ri.return_item_id = st.entity_id
  WHERE st.entity_type = 'RETURN_ITEM' AND st.to_state = 'CANCELLED' AND st.created_at >= '2026-06-01' GROUP BY st.entity_id
)
SELECT 'ITEM' AS kind, it.item_id, it.user_id, it.started, CAST(NULL AS BIGINT) AS return_item_id, CAST(NULL AS STRING) AS requested_at, CAST(NULL AS STRING) AS cancelled_at FROM it
UNION ALL
SELECT 'RETURN', ri.item_id, CAST(NULL AS BIGINT), CAST(NULL AS STRING), ri.return_item_id, ri.requested_at, rc.cancelled_at FROM ri LEFT JOIN rc ON rc.entity_id = ri.return_item_id
