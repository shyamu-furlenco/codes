WITH it0 AS (SELECT id, user_id, catalog_item_id, least(delivery_date, activation_date) AS started FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'), co AS (SELECT user_id, MIN(started) AS joined FROM it0 GROUP BY user_id HAVING MIN(started) BETWEEN '2026-07-01' AND '2026-09-30')
SELECT it0.user_id, c.label AS category, COUNT(1) AS items
FROM it0 JOIN co ON co.user_id = it0.user_id AND it0.started <= date_add(co.joined, 3)
JOIN furlenco_silver.plutus_evolve.collection_products cp ON cp.product_id = it0.catalog_item_id
JOIN furlenco_silver.plutus_evolve.collections c ON c.id = cp.collection_id AND c.collection_type = 'PRODUCT_CONCERN'
GROUP BY 1, 2
