"""July+August 2026 joiners (churn_15d_model cohort) who used the chatbot (MoEngage 'Chatbot Fired') and THEN churned.
Churned = the model's label: placed the request behind their first FULL pickup within 90 days of joining (request day 0-90, IST).
'Then' = at least one chatbot day strictly BEFORE the request day. Writes $JA_DATA/chatbot_then_churned_jul_aug.csv (user ids only, no PII)."""
import os
import numpy as np
import pandas as pd

D = os.environ.get("JA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "ja")) + "/"
IST = pd.Timedelta(minutes=330)
CHURN_DAYS = 90


def naive(s):
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if getattr(s.dt, "tz", None) is not None else s


r = pd.Timestamp(pd.read_pickle(D + "refreshed.pkl").iloc[0, 0])
DATA_END = (r.tz_convert(None) if r.tz is not None else r).normalize() - pd.Timedelta(days=1)

# cohort + outcome exactly as churn_15d_model's setup cell
k = pd.read_pickle(D + "cohort.pkl").assign(acquired=lambda x: pd.to_datetime(x["acquired"]))
fr = pd.read_pickle(D + "full_req.pkl")
fr = fr.assign(pickup_date=naive(fr["pickup_date"]).dt.normalize(), decision_day=(naive(fr["requested_at"]) + IST).dt.normalize())
fr = fr.merge(k[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first = fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort").drop_duplicates("user_id").set_index("user_id")
k["request_date"] = k["user_id"].map(first["decision_day"])
k["pickup_date"] = k["user_id"].map(first["pickup_date"])
k["request_day_n"] = (k["request_date"] - k["acquired"]).dt.days
k["churned_90"] = k["request_day_n"].between(0, CHURN_DAYS)
k["has_moengage_id"] = k["user_id"].isin(set(pd.read_pickle(D + "moe_users.pkl")["user_id"]))

# chatbot days (IST), days 0-90 after joining
ev = pd.read_pickle(D + "chatbot.pkl")
cb = ev[ev["event"] == "Chatbot Fired"][["user_id", "day", "n"]].copy()
cb["day"] = pd.to_datetime(cb["day"])
cb = cb.merge(k[["user_id", "acquired", "request_date", "churned_90"]], on="user_id")
cb["day_n"] = (cb["day"] - cb["acquired"]).dt.days
cb = cb[cb["day_n"].between(0, CHURN_DAYS)]
before = cb[cb["churned_90"] & (cb["day"] < cb["request_date"])]                 # strictly before the request day
same_day = cb[cb["churned_90"] & (cb["day"] == cb["request_date"])]
# for the rate comparison: chatbot use while still a customer (churners: before the request day; others: days 0-90)
while_cust = cb[~cb["churned_90"] | (cb["day"] < cb["request_date"])]

g = before.groupby("user_id").agg(first_chatbot_date=("day", "min"), last_chatbot_before_request=("day", "max"),
                                  chatbot_days_before_request=("day", "nunique"), chatbot_opens_before_request=("n", "sum"))
out = k.set_index("user_id").join(g, how="inner")
out["join_month"] = out["acquired"].dt.strftime("%b-%Y")
out["days_joining_to_request"] = out["request_day_n"].astype(int)
out["days_first_chatbot_to_request"] = (out["request_date"] - out["first_chatbot_date"]).dt.days
out["days_last_chatbot_to_request"] = (out["request_date"] - out["last_chatbot_before_request"]).dt.days
out = out.reset_index()[["user_id", "join_month", "acquired", "first_chatbot_date", "last_chatbot_before_request", "chatbot_days_before_request",
                         "chatbot_opens_before_request", "request_date", "pickup_date", "days_joining_to_request",
                         "days_first_chatbot_to_request", "days_last_chatbot_to_request"]]
out = out.rename(columns={"acquired": "joined_date"}).sort_values(["request_date", "user_id"])
for c in ["joined_date", "first_chatbot_date", "last_chatbot_before_request", "request_date", "pickup_date"]:
    out[c] = pd.to_datetime(out[c]).dt.date
out.to_csv(D + "chatbot_then_churned_jul_aug.csv", index=False)

# ---------------- summary
M = k[k["has_moengage_id"]]
users = set(while_cust["user_id"])
used = M["user_id"].isin(users)
ch = M["churned_90"]
print(f"data to {DATA_END:%d-%b-%Y}; cohort = churn_15d_model ({len(k):,} July+August joiners, {len(M):,} with a MoEngage id)")
print(f"churned within 90 days: {int(k['churned_90'].sum()):,} ({k['churned_90'].mean():.1%} of all joiners)")
print(f"used the chatbot while still a customer (days 0-90): {used.sum():,} ({used.mean():.1%} of joiners with app data)")
print(f"\nCHATBOT THEN CHURNED: {len(out):,} customers")
print(f"  = {len(out) / ch[ch].shape[0]:.1%} of churners with app data ({ch.sum():,}); {len(out) / used.sum():.1%} of chatbot users")
print(f"  by joining month: {out['join_month'].value_counts().to_dict()}")
print(f"  churners whose ONLY chatbot use was on the request day itself (not counted): "
      f"{len(set(same_day['user_id']) - set(before['user_id'])):,}")
print(f"\nchurn within 90 days: chatbot users {ch[used].mean():.1%} vs non-users {ch[~used].mean():.1%} (all joiners with app data {ch.mean():.1%})")
d = out["days_last_chatbot_to_request"]
print(f"\ndays from LAST chatbot use to the request: median {d.median():.0f}; "
      f"1-7 days {(d <= 7).mean():.0%}, 8-30 days {d.between(8, 30).mean():.0%}, 31+ days {(d > 30).mean():.0%}")
f = out["days_first_chatbot_to_request"]
print(f"days from FIRST chatbot use to the request: median {f.median():.0f}")
print(f"chatbot days before the request: median {out['chatbot_days_before_request'].median():.0f}, mean {out['chatbot_days_before_request'].mean():.1f}; "
      f"1 day {(out['chatbot_days_before_request'] == 1).mean():.0%}, 2-3 days {out['chatbot_days_before_request'].between(2, 3).mean():.0%}, "
      f"4+ days {(out['chatbot_days_before_request'] >= 4).mean():.0%}")
print(f"request day after joining: median {out['days_joining_to_request'].median():.0f}")
print(f"\nCSV: {len(out):,} rows -> {D}chatbot_then_churned_jul_aug.csv")
