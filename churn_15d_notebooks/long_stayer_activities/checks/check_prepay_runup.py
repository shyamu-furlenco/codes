"""Checks 1 and 3 for Part A:
1. 'paid ahead for 3+ months' split by tenure (3 / 6 / 12 months): a 6-12 month prepay inside year 1 makes a year-1 churn almost
   impossible, so the gap could be built into the churner definition. If the gap holds for 3-month prepays, it is behaviour.
3. churner run-up: require the churner to stay 30 more days after the window (decision > window end + 30), so a churner's
   last weeks before leaving are not inside the window."""
import pandas as pd
from common import load, run_cell

G = load()
acq, lr = G["acq"], G["raw"]["long_renewal"]
extra = []
for t in [3, 6, 12]:
    x = lr[lr["tenure_in_months"] == t]
    extra.append(x.assign(day=pd.to_datetime(x["day"]), activity=f"paid ahead: {t} months")[["user_id", "day", "activity"]])
X = pd.concat(extra)
X = X[X["user_id"].isin(acq.index)].drop_duplicates()
X["day_n"] = (X["day"] - X["user_id"].map(acq)).dt.days
G["EV"] = pd.concat([G["EV"], X], ignore_index=True)
for t in [3, 6, 12]:
    G["ACTIVITIES"].loc[f"paid ahead: {t} months"] = ["behaviour", pd.Timestamp("2024-01-01")]

A0 = run_cell(dict(G), "c06.py")["PART_A"]
A30 = run_cell(dict(G), "c06.py", {'(base["decision_day_n"] > w1)': '(base["decision_day_n"] > w1 + 30)'})["PART_A"]
rows = ["paid ahead for 3+ months", "paid ahead: 3 months", "paid ahead: 6 months", "paid ahead: 12 months",
        "missed a due date (went overdue)", "charged a late-payment fee", "switched autopay off", "raised a ticket (any)",
        "ticket: billing / renewal / refund", "raised a service request", "ordered more items (upsell)", "had autopay on"]
out = pd.concat({"gap 0": A0.loc[rows, ["long-stayer", "year-1 churner", "stayer vs churner (x)"]],
                 "churner stays 30 more days": A30.loc[rows, ["year-1 churner", "stayer vs churner (x)"]]}, axis=1)
print("Part A pooled (% per 60-day window):")
print(out.to_string())
print("churner customer-windows:", int(A0.loc["had autopay on", "churner rows"]), "->", int(A30.loc["had autopay on", "churner rows"]))
