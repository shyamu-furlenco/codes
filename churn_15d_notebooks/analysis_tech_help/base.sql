WITH rd AS (SELECT explode(sequence(DATE'2026-03-15', DATE'2026-11-15', INTERVAL 1 MONTH)) AS R),
it AS (SELECT i.user_id, i.vertical, least(i.delivery_date, i.activation_date) AS started, i.pickup_date
       FROM furlenco_silver.order_management_systems_evolve.items i
       WHERE i.vertical IN ('FURLENCO_RENTAL', 'UNLMTD') AND i.state <> 'CANCELLED' AND least(i.delivery_date, i.activation_date) IS NOT NULL
         AND (i.pickup_date IS NULL OR i.pickup_date >= '2026-03-15')),
first_start AS (SELECT user_id, MIN(started) AS fs FROM it GROUP BY user_id),
ac AS (SELECT rd.R, it.user_id, MAX(CASE WHEN it.vertical = 'UNLMTD' THEN 1 ELSE 0 END) AS unlmtd
       FROM rd JOIN it ON it.started <= rd.R AND (it.pickup_date IS NULL OR it.pickup_date > rd.R)
       GROUP BY rd.R, it.user_id),
fc AS (SELECT DISTINCT ch.user_id, to_date(from_utc_timestamp(r.created_at, 'Asia/Kolkata')) AS req_day
       FROM furlenco_gold.analytics.rental_churn_query ch
       JOIN furlenco_silver.order_management_systems_evolve.returns r ON r.id = ch.Transaction_id
       WHERE ch.rnk = 1 AND ch.Transaction_type = 'return_item' AND ch.churn_flag = 'FULL' AND ch.pickup_date >= '2026-01-01'),
x AS (SELECT ac.R, ac.user_id, ac.unlmtd,
             CASE WHEN datediff(ac.R, fs.fs) < 90 THEN '0-3m' WHEN datediff(ac.R, fs.fs) < 180 THEN '3-6m' WHEN datediff(ac.R, fs.fs) < 365 THEN '6-12m' ELSE '12m+' END AS tenure,
             MAX(CASE WHEN fc.req_day >= date_sub(ac.R, 45) AND fc.req_day < ac.R THEN 1 ELSE 0 END) AS leaving,
             MIN(CASE WHEN fc.req_day >= ac.R THEN datediff(fc.req_day, ac.R) END) AS days_to_req
      FROM ac JOIN first_start fs ON fs.user_id = ac.user_id LEFT JOIN fc ON fc.user_id = ac.user_id
      GROUP BY ac.R, ac.user_id, ac.unlmtd, 4)
SELECT CAST(R AS STRING) AS R, unlmtd, tenure, COUNT(*) AS active, SUM(leaving) AS already_leaving,
       SUM(CASE WHEN leaving = 0 AND days_to_req < 30 THEN 1 ELSE 0 END) AS req30,
       SUM(CASE WHEN leaving = 0 AND days_to_req < 60 THEN 1 ELSE 0 END) AS req60,
       SUM(CASE WHEN leaving = 0 AND days_to_req < 90 THEN 1 ELSE 0 END) AS req90
FROM x GROUP BY R, unlmtd, tenure ORDER BY R, unlmtd, tenure
