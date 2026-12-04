"""July + August 2026 joiners: stayers who never placed a return request (paying / stopped paying) vs churners (full-return request).
Same-days-after-joining comparison (+ last 30 days and a month earlier), month-since-joining groups, journeys, every event, themes.
Writes $JA_DATA/results_ja.pkl and events_ja.csv."""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("JA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "ja")) + "/"
sys.path.insert(0, os.path.join(HERE, "..", "one_year_activity"))
from labels import THEMES_STAY, THEMES_LEAVE
exec(open(os.path.join(HERE, "..", "july_event_screen", "nb", "c06.py")).read().split("nC, nS = N")[0])   # FAMILIES, family_of, ztest, bh
pd.set_option("display.width", 230); pd.set_option("display.max_columns", 30)
IST = pd.Timedelta(minutes=330)
SEED, TEST = 7, [1243606]
HELD = ["ACTIVE", "RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"]


def naive(s):
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if getattr(s.dt, "tz", None) is not None else s


r = pd.Timestamp(pd.read_pickle(D + "refreshed.pkl").iloc[0, 0])
DATA_END = (r.tz_convert(None) if r.tz is not None else r).normalize() - pd.Timedelta(days=1)

# ---------------------------------------------------------------- groups
k = pd.read_pickle(D + "cohort.pkl")
k["acquired"] = pd.to_datetime(k["acquired"])
k = k[~k["user_id"].isin(TEST)].reset_index(drop=True)
acq = k.set_index("user_id")["acquired"]
rq = pd.read_pickle(D + "returns.pkl")
k["n_requests"] = k["user_id"].map(rq.groupby("user_id").size()).fillna(0).astype(int)
it = pd.read_pickle(D + "items.pkl")
held = it[it["state"].isin(HELD)].assign(charged_till_date=lambda x: pd.to_datetime(x["charged_till_date"]))
k["items_now"] = k["user_id"].map(held.groupby("user_id").size()).fillna(0).astype(int)
k["paid_till"] = k["user_id"].map(held.groupby("user_id")["charged_till_date"].max())
fr = pd.read_pickle(D + "full_req.pkl")
fr = fr.assign(pickup_date=naive(fr["pickup_date"]).dt.normalize(), decision_day=(naive(fr["requested_at"]) + IST).dt.normalize())
fr = fr.merge(k[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first = fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort").drop_duplicates("user_id").set_index("user_id")
k["decision_day_n"] = (k["user_id"].map(first["decision_day"]) - k["acquired"]).dt.days
k["tenure_days"] = (DATA_END - k["acquired"]).dt.days
k["has_moe"] = k["user_id"].isin(set(pd.read_pickle(D + "moe_users.pkl")["user_id"]))
k["join_month"] = k["acquired"].dt.strftime("%b")
paying = k["paid_till"] >= DATA_END - pd.Timedelta(days=30)
never = k["n_requests"] == 0
k["group"] = np.select([k["decision_day_n"] >= 1, never & (k["items_now"] > 0) & paying, never & (k["items_now"] > 0) & ~paying],
                       ["churner", "stayer", "unpaid"], "other")
k["other_reason"] = np.select(
    [k["group"] != "other", k["decision_day_n"] == 0, never & (k["items_now"] == 0), (k["n_requests"] > 0) & (k["items_now"] > 0)],
    ["", "full-return request on the joining day", "never requested, no items now (bought / cancelled)",
     "placed a return request but did not return everything (partial, cancelled or pickup pending)"], "other")
STATUS = pd.crosstab(k["join_month"], k["group"]).reindex(["Jul", "Aug"])
OTHER = k.loc[k["group"] == "other", "other_reason"].value_counts()
K = k[k["group"] != "other"].copy()
print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} joiners | groups {k['group'].value_counts().to_dict()}")
print("other:", OTHER.to_dict())
churn_days = K.loc[K["group"] == "churner", "decision_day_n"]
print("churner decision day:", churn_days.describe(percentiles=[.1, .25, .5, .75, .9]).round(0).to_dict())

# ---------------------------------------------------------------- windows (same days after joining)
rng = np.random.default_rng(SEED)
K["end_n"] = K["decision_day_n"]
st = K["group"] != "churner"
K.loc[st, "end_n"] = np.minimum(rng.choice(churn_days.to_numpy(), size=st.sum()), K.loc[st, "tenure_days"] + 1)
K["end_n"] = K["end_n"].astype(int)
KA = K[K["has_moe"]]
N = KA["group"].value_counts()
N30 = KA[KA["end_n"] >= 30]["group"].value_counts()
N60 = KA[KA["end_n"] >= 60]["group"].value_counts()

# ---------------------------------------------------------------- events
ev = pd.read_pickle(D + "events.pkl")
ev["day"] = pd.to_datetime(ev["day"])
ev = ev[ev["user_id"].isin(K["user_id"]) & (ev["day"] <= DATA_END)]
ev = ev.merge(K[["user_id", "group", "acquired", "end_n", "decision_day_n"]], on="user_id")
ev["day_n"] = (ev["day"] - ev["acquired"]).dt.days
ev = ev[ev["day_n"] >= 0]
ev["family"] = ev["event"].map({e: family_of(e) for e in ev["event"].unique()})
obs = ev[(ev["group"] != "churner") | (ev["day_n"] < ev["decision_day_n"])]          # everything observed while a customer
win = ev[ev["day_n"] < ev["end_n"]]                                                   # same days after joining
back = win["end_n"] - win["day_n"]
late = win[(back <= 30) & (win["end_n"] >= 30)]
early = win[(back > 30) & (back <= 60) & (win["end_n"] >= 60)]
G3 = ["stayer", "unpaid", "churner"]


def shares(df, evs_col="event"):
    return df.groupby([evs_col, "group"])["user_id"].nunique().unstack(fill_value=0).reindex(columns=G3, fill_value=0)


sF, sL, sE = shares(win), shares(late), shares(early)
n_app = int(K["has_moe"].sum())
used = obs.groupby("event")["user_id"].nunique()
days_used = obs.groupby("event").size() / used
first_c = win[win["group"] == "churner"].groupby(["event", "user_id"])["day_n"].min().reset_index().merge(K[["user_id", "end_n"]], on="user_id")
before = (first_c["end_n"] - first_c["day_n"]).groupby(first_c["event"]).median()


def verdict(sF, sE, idx):
    out = pd.DataFrame(index=idx)
    for g in G3:
        out[f"{g} %"] = (100 * sF[g].reindex(idx).fillna(0) / N[g]).round(2)
        out[f"{g} % last 30"] = (100 * sL[g].reindex(idx).fillna(0) / N30[g]).round(2) if sL is not None else np.nan
        out[f"{g} % month earlier"] = (100 * sE[g].reindex(idx).fillna(0) / N60[g]).round(2)
    out["q"] = bh([ztest(sF["stayer"].get(e, 0), N["stayer"], sF["churner"].get(e, 0), N["churner"]) for e in idx])
    out["q early"] = bh([ztest(sE["stayer"].get(e, 0), N60["stayer"], sE["churner"].get(e, 0), N60["churner"]) for e in idx])
    rare = (sF["stayer"].reindex(idx).fillna(0) + sF["churner"].reindex(idx).fillna(0)) < 30
    s_hi, s_hi_e = out["stayer %"] > out["churner %"], out["stayer % month earlier"] > out["churner % month earlier"]
    sig, sig_e = out["q"] < 0.05, out["q early"] < 0.05
    out["verdict"] = np.select(
        [rare, sig & s_hi, sig & ~s_hi & sig_e & ~s_hi_e, sig & ~s_hi],
        ["Too few customers to tell", "More common in stayers", "Higher in churners, already a month+ before leaving",
         "Higher in churners, mostly in their last month"], "No real difference")
    out["stayers vs churners (x)"] = (out["stayer %"] / out["churner %"].replace(0, np.nan)).round(2)
    return out


idx = sorted(set(sF.index) | set(sE.index))
E = verdict(sF, sE, idx)
E.insert(0, "family", E.index.map(family_of))
E.insert(1, "circular", E["family"].isin(CIRCULAR))
E.insert(2, "used by (customers)", used.reindex(E.index).fillna(0).astype(int))
E.insert(3, "used by %", (100 * E["used by (customers)"] / n_app).round(2))
E["days per customer who did it"] = days_used.reindex(E.index).round(1)
E["median days before request (churners)"] = before.reindex(E.index)
E = E.sort_values("used by %", ascending=False)

# themes
TH_ROWS = []
for side, themes in [("stay", THEMES_STAY), ("leave", THEMES_LEAVE)]:
    for name, evs in themes.items():
        TH_ROWS.append((name, side, ", ".join(evs), evs))
tF = pd.DataFrame({t: win[win["event"].isin(evs)].groupby("group")["user_id"].nunique() for t, _, _, evs in TH_ROWS}).T.reindex(columns=G3).fillna(0)
tL = pd.DataFrame({t: late[late["event"].isin(evs)].groupby("group")["user_id"].nunique() for t, _, _, evs in TH_ROWS}).T.reindex(columns=G3).fillna(0)
tE = pd.DataFrame({t: early[early["event"].isin(evs)].groupby("group")["user_id"].nunique() for t, _, _, evs in TH_ROWS}).T.reindex(columns=G3).fillna(0)
sL_bak = sL
sL = tL
TH = verdict(tF, tE, [t for t, *_ in TH_ROWS])
sL = sL_bak
TH.insert(0, "events", [e for _, _, e, _ in TH_ROWS])
TH["gap (stayers - churners, pp)"] = (TH["stayer %"] - TH["churner %"]).round(2)
print("\nTHEMES:\n", TH.drop(columns=["events"]).to_string())

# ---------------------------------------------------------------- month-since-joining groups
BUCKET_FAMILIES = [
    ("return flow", ["return flow (circular)"]),
    ("problems & help", ["service request", "help / chatbot / FAQ", "dispute / query", "dues / outstanding (circular)", "autopay switch-off (ACM)",
                         "plan / order cancellation"]),
    ("shop / swap / buy", ["shopping / checkout", "swap / upgrade", "buy-out / merge (TTO, CTD)", "address / map / relocation", "referral", "bundle break"]),
    ("renew & pay only", ["renewal", "payments / invoices / refunds", "autopay pitch / settings", "tenure change", "care / add-ons (VAS)"]),
]
BUCKETS = ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "left", "no app data"]
MONTHS = [("Month 1", 0, 29), ("Month 2", 30, 59), ("Month 3", 60, 89)]
famsets = obs.assign(m=pd.cut(obs["day_n"], [-1, 29, 59, 89], labels=[m for m, _, _ in MONTHS])).dropna(subset=["m"]) \
    .groupby(["user_id", "m"], observed=True)["family"].apply(set)
B = pd.DataFrame(index=K["user_id"])
for m, a, b in MONTHS:
    col = []
    fm = famsets.xs(m, level="m") if m in famsets.index.get_level_values("m") else pd.Series(dtype=object)
    for uid, dd, hm in zip(K["user_id"], K["decision_day_n"], K["has_moe"]):
        if pd.notna(dd) and dd <= a:
            col.append("left"); continue
        if not hm:
            col.append("no app data"); continue
        f = fm.get(uid)
        if not f:
            col.append("no app use"); continue
        for name, fl in BUCKET_FAMILIES:
            if f & set(fl):
                col.append(name); break
        else:
            col.append("browse only")
    B[m] = col
BUCKET_COUNTS = pd.DataFrame({c: B[c].value_counts() for c in B.columns}).reindex(BUCKETS).fillna(0).astype(int)
TRANS = {f"{a}->{b}": pd.crosstab(B[a], B[b]).reindex(index=BUCKETS, columns=BUCKETS, fill_value=0) for a, b in zip(B.columns[:-1], B.columns[1:])}
LEAVE_NEXT = pd.concat([(B[b] == "left").groupby(B[a]).mean().rename(f"{a} -> left by {b}") for a, b in zip(B.columns[:-1], B.columns[1:])
                        if True], axis=1).mul(100).round(1).drop(index=["left"], errors="ignore")
M1_TO_GROUP = pd.crosstab(B["Month 1"], K.set_index("user_id")["group"], normalize="index").mul(100).round(1).reindex(columns=G3)
M1_TO_GROUP.insert(0, "customers", B["Month 1"].value_counts())
M1_TO_GROUP = M1_TO_GROUP.reindex([b for b in BUCKETS if b in M1_TO_GROUP.index])

# ---------------------------------------------------------------- journeys (from the 1yr analysis)
src = open(os.path.join(HERE, "..", "one_year_activity", "analyse.py")).read()
exec(src[src.index("JOURNEYS = {"):src.index("users_by_event = ")])
ube = obs[obs["user_id"].isin(KA["user_id"])].groupby("event")["user_id"].apply(set)
rows = []
for j, steps in JOURNEYS.items():
    for i, (step, evs) in enumerate(steps):
        rows.append({"journey": j, "step": i + 1, "what": step, "customers": len(set().union(*[ube.get(e, set()) for e in evs])),
                     "events": ", ".join(evs)})
FUNNELS = pd.DataFrame(rows)
FUNNELS["% of app customers"] = (100 * FUNNELS["customers"] / n_app).round(1)
FUNNELS["% of step 1"] = (100 * FUNNELS["customers"] / FUNNELS.groupby("journey")["customers"].transform("first").replace(0, np.nan)).round(1)

# ---------------------------------------------------------------- activity + messages
K["obs_days"] = np.where(K["group"] == "churner", K["decision_day_n"], K["tenure_days"] + 1).clip(min=1)
K["app_days"] = K["user_id"].map(obs.groupby("user_id")["day"].nunique()).fillna(0)
K["app_days_per_30"] = K["app_days"] / K["obs_days"] * 30
ACT = K[K["has_moe"]].groupby("group").agg(customers=("user_id", "size"), no_app_use_pct=("app_days", lambda s: round(100 * (s == 0).mean(), 1)),
                                         median_app_days_per_30=("app_days_per_30", "median"), mean_app_days_per_30=("app_days_per_30", "mean")).round(2).reindex(G3)
msg = pd.read_pickle(D + "messages.pkl").merge(K[["user_id", "group"]], on="user_id")
MSG = (msg.groupby(["event", "group"])["user_id"].nunique().unstack(fill_value=0).reindex(columns=G3).div(N.reindex(G3)) * 100).round(1)

pop = {"joiners": len(k), "groups": k["group"].value_counts().to_dict(), "app": N.to_dict(), "n_app": n_app, "N30": N30.to_dict(),
       "N60": N60.to_dict(), "data_end": DATA_END}
pd.to_pickle({"pop": pop, "STATUS": STATUS, "OTHER": OTHER, "churn_days": churn_days, "E": E, "TH": TH, "BUCKET_COUNTS": BUCKET_COUNTS,
              "TRANS": TRANS, "LEAVE_NEXT": LEAVE_NEXT, "M1_TO_GROUP": M1_TO_GROUP, "FUNNELS": FUNNELS, "ACT": ACT, "MSG": MSG, "B": B,
              "K": K[["user_id", "group", "join_month", "acquired", "decision_day_n", "end_n", "has_moe", "tenure_days"]]}, D + "results_ja.pkl")
E.rename_axis("event").to_csv(D + "events_ja.csv")
print("\nN (app):", N.to_dict(), "| N30:", N30.to_dict(), "| N60:", N60.to_dict())
print("\nSTATUS:\n", STATUS.to_string())
print("\nBUCKETS:\n", BUCKET_COUNTS.to_string())
print("\nLEAVE NEXT:\n", LEAVE_NEXT.to_string())
print("\nM1 -> GROUP:\n", M1_TO_GROUP.to_string())
print("\nACT:\n", ACT.to_string())
print("\nMSG:\n", MSG.to_string())
print("\nsignals:", E["verdict"].value_counts().to_dict())
show = ["family", "stayer %", "unpaid %", "churner %", "stayer % month earlier", "churner % month earlier", "verdict"]
ok = E["verdict"] != "Too few customers to tell"
print("\nSTAYERS MORE:\n", E[ok & (E["verdict"] == "More common in stayers")].sort_values("stayers vs churners (x)", ascending=False)[show].head(25).to_string())
print("\nCHURNERS MORE EARLY (not circular):\n", E[ok & ~E["circular"] & (E["verdict"] == "Higher in churners, already a month+ before leaving")]
      .sort_values("stayers vs churners (x)")[show].head(25).to_string())
