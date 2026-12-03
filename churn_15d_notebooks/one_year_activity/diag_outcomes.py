"""Diagnose two odd outcome buckets: 'left: other exit' and 'leaving: full return requested' with items still held."""
import os
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
IST = pd.Timedelta(minutes=330)
u = pd.read_pickle(D + "cohort.pkl").set_index("user_id")
it = pd.read_pickle(D + "items.pkl")
it["exit_day"] = (pd.to_datetime(it["exit_at"]).dt.tz_localize(None) + IST).dt.normalize() if pd.to_datetime(it["exit_at"]).dt.tz is None \
    else (pd.to_datetime(it["exit_at"]).dt.tz_convert("UTC").dt.tz_localize(None) + IST).dt.normalize()
it["item_start"] = pd.to_datetime(it["item_start"])

a = u[u["outcome_dec1"] == "left: other exit"].index
x = it[it["user_id"].isin(a) & (it["exit_day"] >= "2026-07-01")]
print("LEFT: OTHER EXIT -> final state of the items that left in Jul-Nov:")
print(x["state_now"].value_counts().to_string())
print("customers whose exits were all PICKED_UP:", x.groupby("user_id")["state_now"].apply(lambda s: (s == "PICKED_UP").all()).sum(), "of", len(a))
print("of those, had a return request in the period:", u.loc[a, "return_requests"].gt(0).sum(), "| overdue on 1 Jul:",
      (u.loc[a, "status_jul1"] != "current on 1 Jul").sum())

b = u[u["outcome_dec1"] == "leaving: full return requested, pickup pending"]
print("\nFULL REQUEST BUT STILL HOLDING ITEMS:", len(b))
nb = it[it["user_id"].isin(b.index) & it["exit_day"].isna() & it["state_now"].isin(["ACTIVE", "RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"])]
nb = nb.merge(b[["full_request_day"]], left_on="user_id", right_index=True)
print("held items that started AFTER the full request (came back / re-rented):",
      nb.groupby("user_id").apply(lambda g: (g["item_start"] > g["full_request_day"]).any()).sum())
print("held items that started BEFORE the request (request covers part, or pickup still to come):",
      nb.groupby("user_id").apply(lambda g: (g["item_start"] <= g["full_request_day"]).all()).sum())
print("open (pending) return request:", b["open_request"].sum())
print("full request day by month:", b["full_request_day"].dt.to_period("M").value_counts().sort_index().to_dict())
