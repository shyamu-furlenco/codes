WITH tk AS (
  SELECT `ID` AS tid, `Vertical` AS vertical, `Team` AS team, `Issue Type` AS issue_type, `Priority` AS priority,
         `Escalation Level` AS escalation, `Status` AS status, `Is Reopened` AS reopened, `Reopen Count` AS reopen_count, `Medium` AS medium,
         try_to_timestamp(`Created At`, 'MMMM d, yyyy, h:mm a') AS created_ts,
         try_to_timestamp(`Resolved At`, 'MMMM d, yyyy, h:mm a') AS resolved_ts,
         try_to_timestamp(`Closed At`, 'MMMM d, yyyy, h:mm a') AS closed_ts,
         try_to_timestamp(`Rejected At`, 'MMMM d, yyyy, h:mm a') AS rejected_ts,
         upper(regexp_extract(`Fur ID`, '([A-Za-z]{3}[0-9]{11})', 1)) AS fur,
         regexp_extract(`Fur ID`, '([0-9]{10})', 1) AS phone10,
         regexp_extract(`Kapture Ticket ID`, '([0-9]{12,13})', 1) AS kid
  FROM furlenco_analytics.default.tech_all),
u AS (SELECT id AS user_id, upper(identifier) AS fur, right(regexp_replace(contact_no, '[^0-9]', ''), 10) AS ph
      FROM furlenco_silver.panem_evolve.users),
m AS (SELECT tk.*, coalesce(u1.user_id, u2.user_id) AS user_id,
             CASE WHEN u1.user_id IS NOT NULL THEN 'fur_id' WHEN u2.user_id IS NOT NULL THEN 'phone' ELSE 'not matched' END AS matched_by
      FROM tk LEFT JOIN u u1 ON tk.fur <> '' AND u1.fur = tk.fur
              LEFT JOIN u u2 ON tk.fur = '' AND tk.phone10 <> '' AND u2.ph = tk.phone10
      QUALIFY ROW_NUMBER() OVER (PARTITION BY tk.tid ORDER BY u1.user_id NULLS LAST, u2.user_id) = 1),
k AS (SELECT CAST(ticketId AS STRING) AS kid, dispL1, dispL2, dispL3, dispL4, ticketStatus
      FROM furlenco_silver.groot.kapture_tickets
      WHERE CAST(ticketId AS STRING) IN (SELECT kid FROM tk WHERE kid <> '')
      QUALIFY ROW_NUMBER() OVER (PARTITION BY ticketId ORDER BY _ingested_at DESC) = 1),
it AS (SELECT i.user_id, i.vertical, least(i.delivery_date, i.activation_date) AS started, i.pickup_date
       FROM furlenco_silver.order_management_systems_evolve.items i
       WHERE i.vertical IN ('FURLENCO_RENTAL', 'UNLMTD') AND i.state <> 'CANCELLED' AND least(i.delivery_date, i.activation_date) IS NOT NULL
         AND i.user_id IN (SELECT user_id FROM m WHERE user_id IS NOT NULL)),
act AS (SELECT m.tid,
               SUM(CASE WHEN it.started <= to_date(m.created_ts) AND (it.pickup_date IS NULL OR it.pickup_date > to_date(m.created_ts)) THEN 1 ELSE 0 END) AS active_items,
               SUM(CASE WHEN it.vertical = 'UNLMTD' AND it.started <= to_date(m.created_ts) AND (it.pickup_date IS NULL OR it.pickup_date > to_date(m.created_ts)) THEN 1 ELSE 0 END) AS active_unlmtd,
               MIN(it.started) AS first_start
        FROM m JOIN it ON it.user_id = m.user_id GROUP BY m.tid),
fc AS (SELECT DISTINCT ch.user_id, to_date(from_utc_timestamp(r.created_at, 'Asia/Kolkata')) AS req_day, ch.pickup_date
       FROM furlenco_gold.analytics.rental_churn_query ch
       JOIN furlenco_silver.order_management_systems_evolve.returns r ON r.id = ch.Transaction_id
       WHERE ch.rnk = 1 AND ch.Transaction_type = 'return_item' AND ch.churn_flag = 'FULL' AND ch.pickup_date >= '2025-10-01'
         AND ch.user_id IN (SELECT user_id FROM m WHERE user_id IS NOT NULL)),
ch AS (SELECT m.tid,
              MIN(CASE WHEN fc.req_day >= to_date(m.created_ts) THEN fc.req_day END) AS next_req,
              MAX(CASE WHEN fc.req_day < to_date(m.created_ts) THEN fc.req_day END) AS prev_req,
              MAX(CASE WHEN fc.req_day < to_date(m.created_ts) THEN fc.pickup_date END) AS prev_pickup
       FROM m JOIN fc ON fc.user_id = m.user_id GROUP BY m.tid),
de AS (SELECT date_sub(to_date(MAX(refreshed_at)), 1) AS data_end FROM furlenco_gold.analytics.rental_churn_query)
SELECT m.tid, m.user_id, m.matched_by, m.vertical, m.team, m.issue_type, m.priority, m.escalation, m.status, m.reopened, m.reopen_count, m.medium,
       CAST(m.created_ts AS STRING) AS created_ts, CAST(m.resolved_ts AS STRING) AS resolved_ts, CAST(m.closed_ts AS STRING) AS closed_ts,
       CAST(m.rejected_ts AS STRING) AS rejected_ts,
       CASE WHEN m.kid = '' THEN 'no kapture id' WHEN k.kid IS NULL THEN 'id not found' ELSE 'linked' END AS kapture_link,
       k.dispL1, k.dispL2, k.dispL3, k.dispL4,
       coalesce(act.active_items, 0) AS active_items, coalesce(act.active_unlmtd, 0) AS active_unlmtd, CAST(act.first_start AS STRING) AS first_start,
       CAST(ch.next_req AS STRING) AS next_req, CAST(ch.prev_req AS STRING) AS prev_req, CAST(ch.prev_pickup AS STRING) AS prev_pickup,
       CAST(de.data_end AS STRING) AS data_end
FROM m LEFT JOIN k ON k.kid = m.kid LEFT JOIN act ON act.tid = m.tid LEFT JOIN ch ON ch.tid = m.tid CROSS JOIN de
