WITH coh AS (
  SELECT i.user_id
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.state <> 'CANCELLED'
  GROUP BY i.user_id
  HAVING least(min(i.delivery_date), min(i.activation_date)) <= '2025-07-01'
)
SELECT try_variant_get(r.user_details_id, '$', 'bigint') AS user_id, r.id AS return_id, r.state, r.created_at
FROM furlenco_silver.order_management_systems_evolve.returns r
JOIN coh c ON c.user_id = try_variant_get(r.user_details_id, '$', 'bigint')
WHERE r.vertical = 'FURLENCO_RENTAL' AND r.created_at >= '2026-06-30 18:30:00'
