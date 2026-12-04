"""Turn sql/events.sql (all events per customer and day) into customer actions only, and write sql/messages.sql (our messages, per month)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HERE, "sql", "events.sql")
s = open(p).read()
MSG = "('SMS Sent', 'Email Delivered', 'Notification Received Android', 'Notification Received iOS')"
day = "to_date(from_utc_timestamp(e.event_timestamp, 'Asia/Kolkata'))"
assert "WHERE e.export_day" in s and f"GROUP BY mu.user_id, e.event, {day}" in s
ev = s.replace("WHERE e.export_day", f"WHERE e.event NOT IN {MSG} AND e.export_day")
open(p, "w").write(ev)
msg = (s.replace(f"{day} AS day, count(*) AS n", f"date_trunc('MONTH', {day}) AS month, count(*) AS n")
        .replace("WHERE e.export_day", f"WHERE e.event IN {MSG} AND e.export_day")
        .replace(f"GROUP BY mu.user_id, e.event, {day}", f"GROUP BY mu.user_id, e.event, date_trunc('MONTH', {day})"))
open(os.path.join(HERE, "sql", "messages.sql"), "w").write(msg)
print("events.sql (actions only) and messages.sql written")
