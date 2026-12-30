WITH it0 AS (SELECT id, user_id, catalog_item_id, least(delivery_date, activation_date) AS started FROM furlenco_silver.order_management_systems_evolve.items WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED'), co AS (SELECT user_id, MIN(started) AS joined FROM it0 GROUP BY user_id HAVING MIN(started) BETWEEN '2026-07-01' AND '2026-09-30')
, mu AS (SELECT m.moengage_user_id, m.user_id, co.joined FROM furlenco_silver.moengage.moengage_users m JOIN co ON co.user_id = m.user_id)
SELECT mu.user_id, e.event, datediff(to_date(from_utc_timestamp(e.event_timestamp, 'Asia/Kolkata')), mu.joined) AS day_n, datediff(e.export_day, mu.joined) AS avail_n, COUNT(1) AS n
FROM furlenco_silver.moengage.moengage_events e JOIN mu ON mu.moengage_user_id = e.moengage_user_id
WHERE e.export_day >= '2026-06-30' AND e.export_day <= '2026-11-25' AND e.event_timestamp >= mu.joined AND e.event_timestamp < date_add(mu.joined, 46)
  AND e.event IN ('Address Selection Page Opened','Map Page Opened','Map Page Loaded','ACM Screen Loaded','ACM end mandate heads up screen','ACM end mandate cta clicked','ACM heads up screen cta cancel autopay clicked','ACM end mandate retention bottom sheet cta clicked',
                  'VAS Edit Page Opened','VAS FOMO page Opened','Payment Initiated','Payment Page Loaded','Renewal Success Page Opened With Attribute','App Review Collection Attempted')
GROUP BY 1, 2, 3, 4
