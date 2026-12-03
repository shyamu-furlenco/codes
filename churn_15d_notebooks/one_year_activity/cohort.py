"""Step 1: customers holding rental items on 1-Jul-2026 with 365+ days tenure by then; status on 1 Jul; outcome by 1-Dec-2026.
Writes $OYA_DATA/cohort.pkl (one row per customer)."""
import os
import numpy as np
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
pd.set_option("display.width", 220)
IST = pd.Timedelta(minutes=330)
START, END = pd.Timestamp("2026-07-01"), pd.Timestamp("2026-12-01")     # END = last full day of data
TEST_ACCOUNTS = [1243606]
HELD = ["ACTIVE", "RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"]


def naive(s):
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if getattr(s.dt, "tz", None) is not None else s


it = pd.read_pickle(D + "items.pkl")
it = it[~it["user_id"].isin(TEST_ACCOUNTS)].copy()
it["item_start"] = pd.to_datetime(it["item_start"])
it["acquired"] = pd.to_datetime(it["acquired"])
it["exit_day"] = (naive(it["exit_at"]) + IST).dt.normalize()                 # IST day the item left the customer
# held at the start of 1-Jul: started before 1 Jul, not yet gone on 1 Jul
held_jul = it[(it["item_start"] < START) & (it["exit_day"].isna() | (it["exit_day"] >= START))].copy()
held_jul["overdue_jul1"] = held_jul["state_jul1"].isin(["RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"])

u = held_jul.groupby("user_id").agg(acquired=("acquired", "first"), items_jul1=("item_id", "size"),
                                     items_overdue_jul1=("overdue_jul1", "sum"))
u = u[u["acquired"] <= START - pd.Timedelta(days=365)]
u["tenure_jul1_days"] = (START - u["acquired"]).dt.days
u["status_jul1"] = np.where(u["items_overdue_jul1"] == u["items_jul1"], "all items overdue on 1 Jul", "current on 1 Jul")

# outcome by 1 Dec
mine = it[it["user_id"].isin(u.index)]
held_now = mine[mine["exit_day"].isna() & mine["state_now"].isin(HELD)].assign(charged_till_date=lambda x: pd.to_datetime(x["charged_till_date"]))
now = held_now.groupby("user_id").agg(items_dec1=("item_id", "size"), paid_till=("charged_till_date", "max"))
u = u.join(now)
u["items_dec1"] = u["items_dec1"].fillna(0).astype(int)
exits = mine[mine["exit_day"].between(START, END)]
u["items_picked_up"] = exits[exits["state_now"] == "PICKED_UP"].groupby("user_id").size().reindex(u.index).fillna(0).astype(int)
u["items_bought"] = exits[exits["state_now"] == "PURCHASED"].groupby("user_id").size().reindex(u.index).fillna(0).astype(int)

fr = pd.read_pickle(D + "full_req.pkl")
fr["req_day"] = (naive(fr["requested_at"]) + IST).dt.normalize()
fr = fr[fr["req_day"] >= START]
u["full_request_day"] = fr.groupby("user_id")["req_day"].min().reindex(u.index)
rq = pd.read_pickle(D + "returns.pkl")
rq["day"] = (naive(rq["created_at"]) + IST).dt.normalize()
u["return_requests"] = rq.groupby("user_id").size().reindex(u.index).fillna(0).astype(int)
u["open_request"] = rq[rq["state"].isin(["CREATED", "IN_PROGRESS"])].groupby("user_id").size().reindex(u.index).fillna(0).gt(0)
u["first_request_day"] = rq.groupby("user_id")["day"].min().reindex(u.index)

paying = u["paid_till"] >= END - pd.Timedelta(days=30)
# outcome on 1 Dec. 'Returned everything, then rented again': every item they hold started after their full-return request
# (checked: true for all of them). Customers with no items left but no full-return record in the churn view are still leavers
# (their items were picked up; most placed a return request).
u["outcome_dec1"] = np.select(
    [(u["items_dec1"] == 0) & (u["items_bought"] > 0) & (u["items_picked_up"] == 0),
     u["items_dec1"] == 0,
     u["full_request_day"].notna(),
     u["open_request"],
     paying & (u["items_picked_up"] > 0),
     paying,
     ~paying],
    ["left: bought their items", "left: returned their items", "returned everything, then rented again", "return request pending",
     "still renting, paying (returned some items)", "still renting, paying", "still renting, unpaid 30+ days"], "other")
left = u["outcome_dec1"].str.startswith("left")
last_exit = exits.groupby("user_id")["exit_day"].max().reindex(u.index)
u["left_day"] = u["full_request_day"].fillna(u["first_request_day"]).fillna(last_exit).where(left).clip(upper=END)

print(f"customers holding rental items on 1-Jul-2026 with 365+ days tenure: {len(u):,}")
print(u["status_jul1"].value_counts().to_string())
print("\ntenure on 1 Jul (years):", (u["tenure_jul1_days"] / 365).describe(percentiles=[.25, .5, .75]).round(2).to_dict())
print("\noutcome by 1-Dec-2026, by status on 1 Jul:")
print(pd.crosstab(u["outcome_dec1"], u["status_jul1"], margins=True).to_string())
print("\nleaving month:", u["left_day"].dt.to_period("M").value_counts().sort_index().to_dict())
u.reset_index().to_pickle(D + "cohort.pkl")
