WITH it AS (
  SELECT id, user_id, delivery_date, activation_date
  FROM furlenco_silver.order_management_systems_evolve.items
  WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'
), co AS (
  SELECT user_id, least(MIN(delivery_date), MIN(activation_date)) AS acquired
  FROM it GROUP BY user_id
  HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01'
     AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'
), fr AS (
  SELECT co.user_id, ch.pickup_date,
         to_date(from_utc_timestamp(r.created_at, 'Asia/Kolkata')) AS decision_day
  FROM furlenco_gold.analytics.rental_churn_query ch
  JOIN it ON ch.item_ids = it.id
  JOIN co ON co.user_id = it.user_id
  JOIN furlenco_silver.order_management_systems_evolve.returns r ON r.id = ch.transaction_id
  WHERE ch.rnk = 1 AND ch.Transaction_type = 'return_item' AND ch.churn_flag = 'FULL'
    AND ch.pickup_date >= '2026-07-01' AND ch.pickup_date >= co.acquired
  QUALIFY ROW_NUMBER() OVER (PARTITION BY co.user_id ORDER BY ch.pickup_date, decision_day) = 1
), mu AS (
  SELECT DISTINCT user_id FROM furlenco_silver.moengage.moengage_users
), de AS (
  SELECT date_sub(to_date(MAX(refreshed_at)), 1) AS data_end FROM furlenco_gold.analytics.rental_churn_query
)
SELECT co.user_id, co.acquired, fr.decision_day, fr.pickup_date, CASE WHEN mu.user_id IS NULL THEN 0 ELSE 1 END AS has_moe, de.data_end
FROM co LEFT JOIN fr ON fr.user_id = co.user_id LEFT JOIN mu ON mu.user_id = co.user_id CROSS JOIN de
