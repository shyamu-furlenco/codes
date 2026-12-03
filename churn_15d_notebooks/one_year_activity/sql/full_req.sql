WITH coh AS (
  SELECT i.user_id
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.state <> 'CANCELLED'
  GROUP BY i.user_id
  HAVING least(min(i.delivery_date), min(i.activation_date)) <= '2025-07-01'
),
ci AS (
  SELECT i.id AS item_ids, i.user_id AS cohort_user_id
  FROM furlenco_silver.order_management_systems_evolve.items i JOIN coh c ON c.user_id = i.user_id
  WHERE i.vertical = 'FURLENCO_RENTAL'
)
SELECT ci.cohort_user_id AS user_id, q.rnk, q.pickup_date, r.created_at AS requested_at
FROM furlenco_gold.analytics.rental_churn_query q
JOIN ci ON ci.item_ids = q.item_ids
JOIN furlenco_silver.order_management_systems_evolve.returns r ON r.id = q.transaction_id
WHERE q.Transaction_type = 'return_item' AND q.churn_flag = 'FULL' AND q.pickup_date >= '2026-07-01'
