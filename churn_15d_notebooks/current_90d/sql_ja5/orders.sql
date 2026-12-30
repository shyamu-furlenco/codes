WITH co AS (
  SELECT user_id FROM furlenco_silver.order_management_systems_evolve.items
  WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'
  GROUP BY user_id
  HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01'
     AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'
), it AS (
  SELECT order_id, COUNT(1) AS n_items FROM furlenco_silver.order_management_systems_evolve.items
  WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED' GROUP BY order_id
)
SELECT o.id AS order_id, o.user_id, CAST(o.created_at AS STRING) AS created_at, o.state, o.channel, o.source, o.is_upsell,
       o.is_sfd_selected, o.is_opted_for_early_fulfillment,
       CAST(try_variant_get(o.payment_details_payable, '$.total', 'string') AS DOUBLE) AS payable_total,
       CAST(try_variant_get(o.payment_details_discounts, '$.total', 'string') AS DOUBLE) AS discount_total,
       CAST(try_variant_get(o.payment_details_discounts, '$.viaOffers', 'string') AS DOUBLE) AS discount_offers,
       CAST(CAST(o.logistics_attributes_snapshot_totalvolumeincft AS STRING) AS DOUBLE) AS volume_cft,
       CAST(o.autopay_details_eligible AS STRING) AS autopay_eligible,
       it.n_items
FROM furlenco_silver.order_management_systems_evolve.orders o
JOIN co ON co.user_id = o.user_id
LEFT JOIN it ON it.order_id = o.id
WHERE o.vertical = 'FURLENCO_RENTAL' AND o.created_at >= '2026-04-01'
