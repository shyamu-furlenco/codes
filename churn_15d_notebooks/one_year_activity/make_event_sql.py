"""Write sql/events.sql and sql/messages.sql for the cohort's user ids (ids embedded; the generated files are not committed)."""
import os
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
HERE = os.path.dirname(os.path.abspath(__file__))
ids = ",".join(str(int(x)) for x in pd.read_pickle(D + "cohort.pkl")["user_id"])
MSG = "'SMS Sent', 'Email Delivered', 'Notification Received Android', 'Notification Received iOS'"
base = f"""WITH bu AS (SELECT explode(array({ids})) AS user_id),
mu AS (SELECT m.moengage_user_id, m.user_id FROM furlenco_silver.moengage.moengage_users m JOIN bu ON bu.user_id = m.user_id)
"""
where = "e.export_day >= '2026-06-29' AND e.export_day <= '2026-12-04' AND e.event_timestamp >= '2026-06-30 18:30:00'"
day = "to_date(from_utc_timestamp(e.event_timestamp, 'Asia/Kolkata'))"
open(os.path.join(HERE, "sql", "events.sql"), "w").write(
    base + f"""SELECT mu.user_id, e.event, {day} AS day, count(*) AS n
FROM furlenco_silver.moengage.moengage_events e JOIN mu ON mu.moengage_user_id = e.moengage_user_id
WHERE {where} AND e.event NOT IN ({MSG})
GROUP BY mu.user_id, e.event, {day}""")
open(os.path.join(HERE, "sql", "messages.sql"), "w").write(
    base + f"""SELECT mu.user_id, e.event, date_trunc('MONTH', {day}) AS month, count(*) AS n
FROM furlenco_silver.moengage.moengage_events e JOIN mu ON mu.moengage_user_id = e.moengage_user_id
WHERE {where} AND e.event IN ({MSG})
GROUP BY mu.user_id, e.event, date_trunc('MONTH', {day})""")
open(os.path.join(HERE, "sql", "moe_ids.sql"), "w").write(
    base + "SELECT mu.user_id, mu.moengage_user_id FROM mu")
print("written; ids:", ids.count(",") + 1)
