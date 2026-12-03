"""Selection funnel: how the 70,006 customers were chosen, with counts at each step (from the pulls used by cohort.py)."""
import os
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
IST = pd.Timedelta(minutes=330)
START = pd.Timestamp("2026-07-01")
it = pd.read_pickle(D + "items.pkl")                       # every rental item of customers who first rented on or before 1-Jul-2025
it["item_start"] = pd.to_datetime(it["item_start"])
ex = pd.to_datetime(it["exit_at"])
ex = ex.dt.tz_convert("UTC").dt.tz_localize(None) if ex.dt.tz is not None else ex
it["exit_day"] = (ex + IST).dt.normalize()
n1 = it["user_id"].nunique()
held = it[(it["item_start"] < START) & (it["exit_day"].isna() | (it["exit_day"] >= START))]
n2 = held["user_id"].nunique()
n3 = held[held["user_id"] != 1243606]["user_id"].nunique()
u = pd.read_pickle(D + "cohort.pkl")
print("first rented on/before 1-Jul-2025:", n1)
print("  ...still holding a rental item at the start of 1-Jul-2026:", n2)
print("  ...minus the internal test account:", n3, "(cohort file:", len(u), ")")
print("  left before 1-Jul-2026 (no item held on 1 Jul):", n1 - n2)
print(u["status_jul1"].value_counts().to_dict())
print("tenure on 1 Jul (years) bands:", pd.cut(u["tenure_jul1_days"] / 365, [1, 1.5, 2, 3, 5, 99], right=False).value_counts().sort_index().to_dict())
print("items held on 1 Jul:", u["items_jul1"].describe(percentiles=[.25, .5, .75]).round(1).to_dict())
moe = set(pd.read_pickle(D + "moe_ids.pkl")["user_id"])
print("with app data:", u["user_id"].isin(moe).sum())
