WITH it0 AS (SELECT id, user_id, catalog_item_id, least(delivery_date, activation_date) AS started FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'), co AS (SELECT user_id, MIN(started) AS joined FROM it0 GROUP BY user_id HAVING MIN(started) BETWEEN '2026-07-01' AND '2026-09-30')
, ev AS (SELECT name, created_at, CAST(coalesce(CAST(data_userid AS STRING), CAST(data_user_id AS STRING), CAST(data_item_userid AS STRING)) AS BIGINT) AS user_id
  FROM furlenco_silver.order_management_systems_evolve.events
  WHERE created_at >= '2026-06-20' AND created_at < '2026-11-20'
    AND name IN ('RENTAL_PRODUCT_UP_FOR_RENEWAL','RENEWAL_OVERDUE','RENEWAL_PAYMENT_FAILED','RENEWAL_PAYMENT_ATTEMPT_FAILED','RENEWAL_PAYMENT_RETRY_WINDOW_EXPIRED','RENEWAL_APPLIED','RENEWAL_PAYMENT_COMPLETED','RENEWAL_ORDERED','PENALTY_CREATED','PENALTY_OVERDUE','PRODUCTS_AUTOPAY_UPDATED_EVENT','SETTLEMENT_INITIATED'))
SELECT ev.user_id, ev.name, datediff(to_date(from_utc_timestamp(ev.created_at, 'Asia/Kolkata')), co.joined) AS day_n, COUNT(1) AS n
FROM ev JOIN co ON co.user_id = ev.user_id GROUP BY 1, 2, 3
