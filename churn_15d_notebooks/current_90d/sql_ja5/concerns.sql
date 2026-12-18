WITH co AS (
  SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items
  WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'
  GROUP BY user_id
  HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01'
     AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'
), pc AS (
  SELECT p.id AS concern_id, try_variant_get(p.user_details_id, '$', 'bigint') AS user_id, p.vertical,
         p.plutus_concern_category_name AS category, p.created_at
  FROM furlenco_silver.order_management_systems_evolve.product_concerns p
  WHERE p.created_at >= '2026-06-24' AND p.deleted_at IS NULL
)
SELECT pc.concern_id, pc.user_id, pc.vertical, pc.category, CAST(pc.created_at AS STRING) AS created_at,
       st.from_state, st.to_state, CAST(st.created_at AS STRING) AS st_at,
       sv.service_type, CAST(sv.created_at AS STRING) AS service_at
FROM pc
JOIN co ON co.user_id = pc.user_id
LEFT JOIN furlenco_silver.order_management_systems_evolve.state_transitions st
  ON st.entity_type = 'PRODUCT_CONCERN' AND st.entity_id = pc.concern_id AND st.created_at >= '2026-06-24'
LEFT JOIN furlenco_silver.order_management_systems_evolve.services sv
  ON sv.product_concern_id = pc.concern_id AND sv.deleted_at IS NULL
