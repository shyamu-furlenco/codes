WITH coh AS (
  SELECT i.user_id, least(min(i.delivery_date), min(i.activation_date)) AS acquired
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.state <> 'CANCELLED'
  GROUP BY i.user_id
  HAVING least(min(i.delivery_date), min(i.activation_date)) <= '2025-07-01'
),
it AS (
  SELECT i.id AS item_id, i.user_id, c.acquired, least(i.delivery_date, i.activation_date) AS item_start, i.state AS state_now,
         i.charged_till_date
  FROM furlenco_silver.order_management_systems_evolve.items i
  JOIN coh c ON c.user_id = i.user_id
  WHERE i.vertical = 'FURLENCO_RENTAL'
),
st AS (
  SELECT s.entity_id AS item_id, s.to_state, s.created_at
  FROM furlenco_silver.order_management_systems_evolve.state_transitions s
  JOIN it ON it.item_id = s.entity_id
  WHERE s.entity_type = 'ITEM'
),
ex AS (
  SELECT item_id, min(created_at) AS exit_at
  FROM st WHERE to_state IN ('PICKED_UP', 'PURCHASED', 'SWAPPED', 'RELOCATED', 'CANCELLED')
  GROUP BY item_id
),
j1 AS (
  SELECT item_id, to_state AS state_jul1
  FROM st WHERE created_at < '2026-06-30 18:30:00'
  QUALIFY row_number() OVER (PARTITION BY item_id ORDER BY created_at DESC) = 1
)
SELECT it.user_id, it.item_id, it.acquired, it.item_start, it.state_now, it.charged_till_date, ex.exit_at, j1.state_jul1
FROM it LEFT JOIN ex ON ex.item_id = it.item_id LEFT JOIN j1 ON j1.item_id = it.item_id
