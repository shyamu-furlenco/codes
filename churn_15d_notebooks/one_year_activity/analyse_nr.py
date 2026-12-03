"""Step 2: what active 1yr+ customers do in the app (MoEngage, 1-Jul..1-Dec-2026), how they move month to month, and which events
differ between those who stay and those who leave. Writes results.pkl, events_all.csv and chart PNGs to $OYA_DATA.
False-read guards:
  * messages we sent (email / SMS / push delivered) are kept apart, never counted as activity
  * every event is counted once per customer per day (screens that fire several times per visit don't inflate counts)
  * a leaver's events count only up to the day before they left (nothing after leaving)
  * stay-vs-leave comparisons use the SAME number of days: the 30 days before a leaver's leaving day, and for stayers the 30 days
    before a reference day drawn from the leavers' leaving days (same weeks); plus an 'early' check (days 31-60 before)
  * return-flow and dues pages are flagged as circular for leavers (they are how a customer leaves)
"""
import os
from math import erfc, sqrt
import numpy as np
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
HERE = os.path.dirname(os.path.abspath(__file__))
pd.set_option("display.width", 230); pd.set_option("display.max_columns", 30)
START, END = pd.Timestamp("2026-07-01"), pd.Timestamp("2026-12-01")
SEED = 7
exec(open(os.path.join(HERE, "..", "july_event_screen", "nb", "c06.py")).read().split("nC, nS = N")[0])   # FAMILIES, family_of, ztest, bh

u = pd.read_pickle(D + "cohort.pkl")
ev = pd.read_pickle(D + "events.pkl")
msg = pd.read_pickle(D + "messages.pkl")
ev["day"] = pd.to_datetime(ev["day"])
ev = ev[(ev["day"] >= START) & (ev["day"] <= END)]
ev["family"] = ev["event"].map({e: family_of(e) for e in ev["event"].unique()})
u["has_moe"] = u["user_id"].isin(set(pd.read_pickle(D + "moe_ids.pkl")["user_id"]))
u["end_day"] = u["left_day"].fillna(END + pd.Timedelta(days=1))            # first day NOT counted (leaving day, or after the data)
ev = ev.merge(u[["user_id", "end_day"]], on="user_id")
ev = ev[ev["day"] < ev["end_day"]]                                          # nothing on or after the leaving day

GROUP = {"still renting, paying": "stayer", "still renting, paying (returned some items)": "stayer",
         "left: returned their items": "leaver", "still renting, unpaid 30+ days": "unpaid"}
u["group"] = u["outcome_dec1"].map(GROUP).fillna("other")
ra = pd.read_pickle(D + "returns_all.pkl")
u["never_requested"] = ~u["user_id"].isin(set(ra["user_id"]))
u["group"] = np.select([u["never_requested"] & (u["outcome_dec1"] == "still renting, paying"),
                        u["never_requested"] & (u["outcome_dec1"] == "still renting, unpaid 30+ days"),
                        u["outcome_dec1"] == "left: returned their items"], ["stayer", "unpaid", "leaver"], "other")
POP = u[u["never_requested"] & (u["items_dec1"] > 0)].copy()
popset = set(POP["user_id"])
evP = ev[ev["user_id"].isin(popset)]

# ---------------------------------------------------------------- 1. population funnel
pop = {"active 1yr+ customers on 1 Jul": len(u), "never placed a return request": int(u["never_requested"].sum()),
       "never requested, still hold items on 1 Dec": len(POP), "  with a MoEngage id (app data)": int(POP["has_moe"].sum()),
       "  used the app at least once (1 Jul - 1 Dec)": int(POP["user_id"].isin(ev["user_id"]).sum())}
OUTCOME = u["outcome_dec1"].value_counts()
STATUS_X_OUTCOME = pd.crosstab(u["status_jul1"], u["outcome_dec1"])

# ---------------------------------------------------------------- 2. journeys: step funnels (customers who did each step at least once)
JOURNEYS = {
    "Renewal": [("opened renewals page", ["Renewals Page Opened"]), ("selected products", ["Products Selected for Renewal"]),
                ("opened summary", ["Renewal Summary Page Opened"]), ("started payment", ["Renewal Payment Initiated"]),
                ("renewal success", ["Renewal Success Page Opened"])],
    "Autopay": [("saw autopay pitch", ["Autopay Pitch Opened"]), ("accepted", ["Autopay Pitch Accepted"]), ("denied", ["Autopay Pitch Denied"])],
    "Autopay switch-off": [("opened manage-autopay", ["ACM Screen Loaded"]), ("end-mandate clicked", ["ACM end mandate cta clicked"]),
                           ("cancel autopay clicked", ["ACM heads up screen cta cancel autopay clicked"]),
                           ("end-mandate status", ["ACM End Mandate status screen loaded"])],
    "Return": [("opened return screen", ["Return Products Screen Opened"]), ("selected items", ["Return Products Proceed Clicked"]),
               ("chose a reason", ["Return Reason Selected"]), ("saw retention pitch", ["Retention Pitch Loaded"]),
               ("picked a pickup slot", ["Return Slot Selected"]), ("submitted return", ["Return Success Page Opened"])],
    "Shopping": [("browsed products", ["PLP Page Loaded", "PDP Page Loaded"]), ("added to cart", ["Product Added to Cart"]),
                 ("viewed cart", ["Cart Viewed"]), ("order summary", ["Order Summary Loaded"]), ("placed order", ["Order Placed"])],
    "Swap / upgrade": [("opened swap", ["Swap Landing Screen Loaded"]), ("chose product", ["Swap Product Selected"]),
                       ("swap cart", ["Swap Cart Loaded"]), ("proceeded to pay", ["Swap Order Summary Proceed to Payment Tapped"])],
    "Buy-out (TTO)": [("saw buy-out pitch", ["TTO Pitch Loaded"]), ("buy-out product page", ["TTO Product Selection Loaded"]),
                      ("chose product", ["TTO Product Selected"]), ("proceeded to checkout", ["TTO Proceed to Checkout"]),
                      ("bought", ["TTO Success Screen"])],
    "Service request": [("opened report-an-issue", ["Report a Product Issue Product Selection Screen Opened"]),
                        ("issue reported", ["Product Issue Reported Success Screen"]),
                        ("tracked request", ["Track Product Issue Request Listing Opened"])],
    "Dues": [("opened dues page", ["Outstanding Settlements Page Opened"]), ("clicked pay now", ["Pay Now Button Clicked"]),
             ("dues paid", ["Outstanding Settlements Success"])],
    "Relocation": [("opened relocation", ["Relocation Landing Screen Loaded"]), ("relocation cart", ["Relocation Cart Screen Loaded"]),
                   ("relocation booked", ["Relocation Order Success Screen Loaded"])],
    "Help": [("help centre", ["Help Centre Visited"]), ("chatbot", ["Chatbot Fired"]), ("FAQ page", ["FAQ Page Opened"])],
}
users_by_event = evP.groupby("event")["user_id"].apply(set)
n_app = pop["  with a MoEngage id (app data)"]
fun_rows = []
for j, steps in JOURNEYS.items():
    prev = None
    for i, (step, evs) in enumerate(steps):
        s = set().union(*[users_by_event.get(e, set()) for e in evs])
        n = len(s)
        fun_rows.append({"journey": j, "step": i + 1, "what": step, "customers": n, "% of app customers": round(100 * n / n_app, 1),
                         "% of step 1": round(100 * n / max(fun_rows[-i]["customers"] if i else n, 1), 1) if i else 100.0,
                         "events": ", ".join(evs)})
FUNNELS = pd.DataFrame(fun_rows)
# fix % of step 1 (computed against the journey's first step)
first = FUNNELS.groupby("journey")["customers"].transform("first")
FUNNELS["% of step 1"] = (100 * FUNNELS["customers"] / first.replace(0, np.nan)).round(1)

# ---------------------------------------------------------------- 3. monthly buckets and movement
BUCKETS = ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "left", "no app data"]
BUCKET_FAMILIES = [
    ("return flow", ["return flow (circular)"]),
    ("problems & help", ["service request", "help / chatbot / FAQ", "dispute / query", "dues / outstanding (circular)",
                         "autopay switch-off (ACM)", "plan / order cancellation"]),
    ("shop / swap / buy", ["shopping / checkout", "swap / upgrade", "buy-out / merge (TTO, CTD)", "address / map / relocation", "referral",
                           "bundle break"]),
    ("renew & pay only", ["renewal", "payments / invoices / refunds", "autopay pitch / settings", "tenure change", "care / add-ons (VAS)"]),
]
MONTHS = pd.period_range("2026-07", "2026-11", freq="M")
ev["month"] = ev["day"].dt.to_period("M")
fam_month = ev.groupby(["user_id", "month"])["family"].apply(set)
B = pd.DataFrame(index=POP["user_id"])
for mth in MONTHS:
    col = []
    fm = fam_month.xs(mth, level="month") if mth in fam_month.index.get_level_values("month") else pd.Series(dtype=object)
    ms = mth.start_time
    for uid, ld, hm in zip(POP["user_id"], POP["left_day"], POP["has_moe"]):
        if pd.notna(ld) and ld <= ms:
            col.append("left"); continue
        if not hm:
            col.append("no app data"); continue
        fams = fm.get(uid)
        if not fams:
            col.append("no app use"); continue
        for name, fl in BUCKET_FAMILIES:
            if fams & set(fl):
                col.append(name); break
        else:
            col.append("browse only")
    B[str(mth)] = col
BUCKET_COUNTS = pd.DataFrame({c: B[c].value_counts() for c in B.columns}).reindex(BUCKETS).fillna(0).astype(int)
TRANS = {f"{a}->{b}": pd.crosstab(B[a], B[b]).reindex(index=BUCKETS, columns=BUCKETS, fill_value=0)
         for a, b in zip(B.columns[:-1], B.columns[1:])}
# July bucket -> outcome by 1 Dec (people still with us at the start of July)
JUL_TO_OUT = pd.crosstab(B["2026-07"], u.set_index("user_id")["outcome_dec1"], normalize="index").mul(100).round(1)
JUL_TO_OUT.insert(0, "customers", B["2026-07"].value_counts())
JUL_TO_OUT = JUL_TO_OUT.reindex([b for b in BUCKETS if b in JUL_TO_OUT.index])
# leave rate per month by the bucket of the month before
leave_next = []
for a, b in zip(B.columns[:-1], B.columns[1:]):
    x = B[B[a] != "left"]
    leave_next.append((x[b] == "left").groupby(x[a]).mean().rename(f"{a} -> left by {b}"))
LEAVE_NEXT = (pd.concat(leave_next, axis=1) * 100).round(1).reindex([b for b in BUCKETS if b not in ("left",)])

# ---------------------------------------------------------------- 4. every event: who does it, and stayers vs leavers on the same days
rng = np.random.default_rng(SEED)
L = u[(u["group"] == "leaver") & u["has_moe"] & (u["left_day"] >= START + pd.Timedelta(days=30))].copy()
L["ref"] = L["left_day"]
others = u[u["group"].isin(["stayer", "unpaid"]) & u["has_moe"]].copy()
others["ref"] = rng.choice(L["ref"].to_numpy(), size=len(others))
R = pd.concat([L, others])[["user_id", "group", "ref"]]
e2 = ev.merge(R, on="user_id")
e2["back"] = (e2["ref"] - e2["day"]).dt.days                                  # 1 = the day before the reference day
late = e2[e2["back"].between(1, 30)]
early_ok = R[R["ref"] >= START + pd.Timedelta(days=60)]
early = e2[e2["back"].between(31, 60) & e2["user_id"].isin(early_ok["user_id"])]
nR, nE = R["group"].value_counts(), early_ok["group"].value_counts()


def share(df, n):
    return (df.groupby(["event", "group"])["user_id"].nunique().unstack(fill_value=0)
            .reindex(columns=["stayer", "leaver", "unpaid"], fill_value=0))


sl, se = share(late, nR), share(early, nE)
allu = evP.groupby("event").agg(customers=("user_id", "nunique"), days=("day", "count"))
E = pd.DataFrame(index=sorted(ev["event"].unique()))
E["family"] = E.index.map(family_of)
E["circular for leavers"] = E["family"].isin(CIRCULAR)
E["customers (all, Jul-Nov)"] = allu["customers"]
E["% of app customers"] = (100 * allu["customers"] / n_app).round(2)
E["days per customer who did it"] = (allu["days"] / allu["customers"]).round(1)
for g in ["stayer", "leaver", "unpaid"]:
    E[f"{g} % (30 d)"] = (100 * sl[g].reindex(E.index).fillna(0) / nR[g]).round(2)
    E[f"{g} % (days 31-60)"] = (100 * se[g].reindex(E.index).fillna(0) / nE[g]).round(2)
E["stayer vs leaver (x)"] = (E["stayer % (30 d)"] / E["leaver % (30 d)"].replace(0, np.nan)).round(2)
E["stayer vs leaver, days 31-60 (x)"] = (E["stayer % (days 31-60)"] / E["leaver % (days 31-60)"].replace(0, np.nan)).round(2)
E["q (30 d)"] = bh([ztest(sl["stayer"].get(e, 0), nR["stayer"], sl["leaver"].get(e, 0), nR["leaver"]) for e in E.index])
E["q (days 31-60)"] = bh([ztest(se["stayer"].get(e, 0), nE["stayer"], se["leaver"].get(e, 0), nE["leaver"]) for e in E.index])
rare = (sl["stayer"].reindex(E.index).fillna(0) + sl["leaver"].reindex(E.index).fillna(0)) < 30
E["signal"] = np.select(
    [rare,
     (E["q (30 d)"] < 0.05) & (E["stayer vs leaver (x)"] > 1) & (E["q (days 31-60)"] < 0.05) & (E["stayer vs leaver, days 31-60 (x)"] > 1),
     (E["q (30 d)"] < 0.05) & (E["stayer vs leaver (x)"] > 1),
     (E["q (30 d)"] < 0.05) & (E["stayer vs leaver (x)"] < 1) & (E["q (days 31-60)"] < 0.05) & (E["stayer vs leaver, days 31-60 (x)"] < 1),
     (E["q (30 d)"] < 0.05) & (E["stayer vs leaver (x)"] < 1)],
    ["too rare", "stayers more (also a month earlier)", "stayers more (last 30 days only)", "leavers more (also a month earlier)",
     "leavers more (last 30 days only)"], "no difference")
E = E.sort_values(["% of app customers"], ascending=False)

# themes: plain behaviours (customer did ANY of the theme's events), same windows as the event table
import sys
sys.path.insert(0, HERE)
from labels import THEMES_STAY, THEMES_LEAVE


def theme_table(themes, side):
    rows = []
    for name, evs in themes.items():
        a = late[late["event"].isin(evs)].groupby("group")["user_id"].nunique().reindex(["stayer", "leaver", "unpaid"]).fillna(0)
        b = early[early["event"].isin(evs)].groupby("group")["user_id"].nunique().reindex(["stayer", "leaver", "unpaid"]).fillna(0)
        r = {"theme": name, "side": side, "events": ", ".join(evs)}
        for g in ["stayer", "leaver", "unpaid"]:
            r[f"{g} %"] = round(100 * a[g] / nR[g], 1)
            r[f"{g} % month earlier"] = round(100 * b[g] / nE[g], 1)
        r["p"] = ztest(a["stayer"], nR["stayer"], a["leaver"], nR["leaver"])
        r["p early"] = ztest(b["stayer"], nE["stayer"], b["leaver"], nE["leaver"])
        rows.append(r)
    return rows


TH = pd.DataFrame(theme_table(THEMES_STAY, "stay") + theme_table(THEMES_LEAVE, "leave"))
TH["q"], TH["q early"] = bh(TH["p"]), bh(TH["p early"])
hi_s = TH["stayer %"] > TH["leaver %"]
hi_s_e = TH["stayer % month earlier"] > TH["leaver % month earlier"]
TH["verdict"] = np.select(
    [(TH["q"] < 0.05) & hi_s & (TH["q early"] < 0.05) & hi_s_e, (TH["q"] < 0.05) & hi_s,
     (TH["q"] < 0.05) & ~hi_s & (TH["q early"] < 0.05) & ~hi_s_e, (TH["q"] < 0.05) & ~hi_s],
    ["More common in stayers", "More in stayers (last month only)", "Early warning: higher in leavers a month+ before",
     "Higher in leavers only in their last month"], "No real difference")
print("\nTHEMES:\n", TH.drop(columns=["events", "p", "p early"]).to_string(index=False))

# messages we sent (kept apart)
msg = msg.merge(u[["user_id", "group"]], on="user_id")
MSG = (msg.groupby(["event", "group"])["user_id"].nunique().unstack(fill_value=0).reindex(columns=["stayer", "leaver", "unpaid"])
       .div(u[u["has_moe"]]["group"].value_counts().reindex(["stayer", "leaver", "unpaid"])) * 100).round(1)

# activity level per customer (customer actions only), per 30 days with us
act = ev.groupby("user_id")["day"].nunique()
u["app_days"] = u["user_id"].map(act).fillna(0)
u["days_with_us"] = ((u["end_day"] - START).dt.days).clip(lower=1)
u["app_days_per_30"] = u["app_days"] / u["days_with_us"] * 30
ACT = (u[u["has_moe"] & u["group"].isin(["stayer", "unpaid", "leaver"])].groupby("group").agg(customers=("user_id", "size"), no_app_use_pct=("app_days", lambda s: round(100 * (s == 0).mean(), 1)),
                                                   median_app_days_per_30=("app_days_per_30", "median"),
                                                   mean_app_days_per_30=("app_days_per_30", "mean")).round(2))

pd.to_pickle({"pop": pop, "OUTCOME": OUTCOME, "STATUS_X_OUTCOME": STATUS_X_OUTCOME, "FUNNELS": FUNNELS, "BUCKET_COUNTS": BUCKET_COUNTS,
              "TRANS": TRANS, "JUL_TO_OUT": JUL_TO_OUT, "LEAVE_NEXT": LEAVE_NEXT, "E": E, "MSG": MSG, "ACT": ACT,
              "nR": nR, "nE": nE, "B": B, "TH": TH, "POP_N": len(POP)}, D + "results_nr.pkl")
E.rename_axis("event").to_csv(D + "events_nr.csv")

print("POPULATION:", pop)
print("\nOUTCOME by 1 Dec:\n", OUTCOME.to_string())
print("\nACTIVITY per outcome:\n", ACT.to_string())
print("\nFUNNELS:\n", FUNNELS.drop(columns="events").to_string(index=False))
print("\nBUCKETS per month:\n", BUCKET_COUNTS.to_string())
print("\nJULY BUCKET -> OUTCOME (%):\n", JUL_TO_OUT.to_string())
print("\nLEAVE NEXT MONTH by bucket (%):\n", LEAVE_NEXT.to_string())
print(f"\nCOMPARISON groups (30 d): {nR.to_dict()} | early (31-60 d): {nE.to_dict()}")
print("signals:", E["signal"].value_counts().to_dict())
show = ["family", "% of app customers", "stayer % (30 d)", "leaver % (30 d)", "unpaid % (30 d)", "stayer vs leaver (x)",
        "stayer % (days 31-60)", "leaver % (days 31-60)", "stayer vs leaver, days 31-60 (x)", "signal"]
ok = E["signal"] != "too rare"
print("\nSTAYERS MORE:\n", E[ok & E["signal"].str.startswith("stayers")].sort_values("stayer vs leaver (x)", ascending=False)[show].head(30).to_string())
print("\nLEAVERS MORE (not circular):\n", E[ok & ~E["circular for leavers"] & E["signal"].str.startswith("leavers")]
      .sort_values("stayer vs leaver (x)")[show].head(30).to_string())
print("\nTOP 40 EVENTS BY REACH:\n", E[show].head(40).to_string())
print("\nMESSAGES WE SENT (% of customers with app data):\n", MSG.to_string())
