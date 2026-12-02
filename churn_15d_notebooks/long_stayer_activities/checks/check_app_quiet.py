"""Check 2 for Part B app: are long-stayers really quieter, or do leavers just use the app to leave?
   app days counted (a) on all families, (b) without the circular families, (c) also without the leaving-like families
   (help / chatbot, service request, account / orders incl. address and map pages, buy-out, swap, autopay switch-off);
   in two windows: days -30..-1 (as in the notebook) and days -60..-31 (reference days from 1-Sep-2026, so the window
   starts after the app data does)."""
import numpy as np
import pandas as pd
from common import DATA, NB, load, run_cell

G = load()
G = run_cell(G, "c07.py")
B = G["B"]
c08 = open(NB + "c08.py").read()
exec(c08.split("# ---- spark reads ----")[0], G)
family_of, SYSTEM = G["family_of"], G["SYSTEM"]
app = pd.read_pickle(DATA + "app.pkl")
ap = app[~app["event"].isin(SYSTEM)].assign(day=lambda x: pd.to_datetime(x["day"])).merge(B[["user_id", "group", "ref_day"]], on="user_id")
ap["family"] = ap["event"].map({e: family_of(e) for e in ap["event"].unique()})
ap["off"] = (ap["ref_day"] - ap["day"]).dt.days
CIRC = ["return flow (circular)", "dues / payments (circular)"]
LEAVE_LIKE = CIRC + ["help / chatbot", "service request", "account / orders", "buy-out / merge", "swap / upgrade", "autopay switch-off flow"]
rows = []
for lo, hi, ref_from in [(1, 30, None), (31, 60, "2026-09-01")]:
    b = B if ref_from is None else B[B["ref_day"] >= ref_from]
    for name, drop in [("all families", []), ("without circular", CIRC), ("without leaving-like", LEAVE_LIKE)]:
        a = ap[ap["off"].between(lo, hi) & ~ap["family"].isin(drop) & ap["user_id"].isin(b["user_id"])]
        days = a.groupby("user_id")["day"].nunique().reindex(b["user_id"]).fillna(0).to_numpy()
        t = pd.DataFrame({"group": b["group"].to_numpy(), "days": days}).groupby("group")["days"]
        for g, s in t:
            rows.append({"window": f"days -{hi}..-{lo}", "counted": name, "group": g, "customers": len(s),
                         "no app use %": round((s == 0).mean() * 100, 1), "median days": s.median(), "mean days": round(s.mean(), 2)})
out = pd.DataFrame(rows).set_index(["window", "counted", "group"])
print(out.to_string())

# families in the earlier window (-60..-31), reference days from 1-Sep
b = B[B["ref_day"] >= "2026-09-01"]
a = ap[ap["off"].between(31, 60) & ap["user_id"].isin(b["user_id"])]
n = b["group"].value_counts()
fam = (a.groupby(["family", "group"])["user_id"].nunique().unstack(fill_value=0) / n * 100).round(1)
fam["x"] = (fam["long-stayer"] / fam["long-tenure leaver"]).round(2)
print("\nfamilies, days -60..-31:")
print(fam.sort_values("x").to_string())
