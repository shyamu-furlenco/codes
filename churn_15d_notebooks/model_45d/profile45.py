"""45-day churners vs later churners vs stayers (July + August joiners with a MoEngage id, data to 30-Nov)."""
import numpy as np, pandas as pd
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 60)
rng = np.random.default_rng(42)
c = pd.read_csv("ja2/cohort2.csv", parse_dates=["acquired", "decision_day"]); c = c[c.has_moe == 1].copy()
c["d"] = (c.decision_day - c.acquired).dt.days
c["group"] = np.select([c.d.between(0, 13), c.d.between(14, 45), c.d.between(46, 90)], ["0. churn days 0-13", "A. churn days 14-45", "B. churn days 46-90"],
                       "C. stayed past day 90")
G = c.set_index("user_id")["group"]; dd = c.set_index("user_id")["d"]
print(c["group"].value_counts().sort_index().to_string(), "\n")
A, B, Cc = "A. churn days 14-45", "B. churn days 46-90", "C. stayed past day 90"
grp3 = [A, B, Cc]

# ---------- 1. at joining: order facts (as of day 14, from the feature table) and product categories ----------
D = pd.read_pickle("diag_D.pkl"); d14 = D[D.scoring_day == 14].set_index("user_id")
d14["group"] = G.reindex(d14.index)
d14["platform"] = np.select([d14.src_ios == 1, d14.src_android == 1, d14.src_mweb == 1, d14.src_web == 1], ["iOS", "Android", "mobile web", "web"], "offline / other")
prof = d14[d14.group.isin(grp3)].groupby("group").agg(customers=("join_items", "size"), median_items=("join_items", "median"),
       median_paid=("join_payable", "median"), median_discount_share=("join_discount_share", "median"), median_volume_cft=("join_volume_cft", "median"),
       upsell_by_day14_pct=("upsell_orders_before_S", lambda s_: 100 * (s_ > 0).mean()))
print("1a. AT JOINING (medians):"); print(prof.round(2).to_string(), "\n")
plat = pd.crosstab(d14.group, d14.platform, normalize="index").mul(100).round(1).loc[grp3]
print("1b. PLATFORM of the joining order (% of each group):"); print(plat.to_string(), "\n")
cat = pd.read_csv("ja2/join_categories.csv"); cat["group"] = cat.user_id.map(G)
has = cat[cat.group.isin(grp3)].assign(v=1).pivot_table(index="user_id", columns="category", values="v", aggfunc="max").fillna(0)
has["group"] = has.index.map(G)
cr = has.groupby("group").mean().T.mul(100); cr = cr[cr[Cc] >= 2]
cr["A vs C"] = (cr[A] / cr[Cc]).round(2)
print("1c. PRODUCT CATEGORIES received at joining (% of customers with at least one; categories held by >= 2% of stayers):")
print(cr[grp3 + ["A vs C"]].round(1).sort_values("A vs C", ascending=False).to_string(), "\n")
# churn rate by number of items
d14["items_band"] = pd.cut(d14.join_items, [-1, 1, 2, 4, 1e9], labels=["1", "2", "3-4", "5+"])
x = d14[d14.group != "0. churn days 0-13"]
print("1d. 45-day churn rate by items at joining:", (x.groupby("items_band", observed=True)["group"].apply(lambda s_: 100 * (s_ == A).mean())).round(2).to_dict(), "\n")

# ---------- 2. app events: first 2 weeks (days 0-13) and the last 7 days before the request ----------
ev = pd.read_csv("ja2/events45.csv"); ev["group"] = ev.user_id.map(G); ev = ev[ev.group.isin(grp3)]
n_g = c[c.group.isin(grp3)].groupby("group").size()
def rates(e, users_per_group):
    u = e.groupby(["event", "group"])["user_id"].nunique().unstack("group").reindex(columns=grp3).fillna(0)
    return u.div(users_per_group.reindex(grp3), axis=1).mul(100)
def rank(r, label, min_a=3.0):
    r = r[(r[A] >= min_a)].copy(); r["A vs C"] = (r[A] / r[Cc].clip(lower=0.05)).round(2); r["A minus C (pts)"] = (r[A] - r[Cc]).round(1)
    hi = r.sort_values("A vs C", ascending=False).head(20); lo = r.sort_values("A vs C").head(10)
    print(f"2{label}. MORE common in 45-day churners (% of customers who did it at least once; event done by >= {min_a}% of churners):")
    print(hi.round(1).to_string()); print(f"\n2{label}. LESS common in 45-day churners:"); print(lo.round(1).to_string(), "\n")
    return r
first = rank(rates(ev[ev.day_n.between(0, 13)], n_g), "a [FIRST 2 WEEKS, days 0-13]")
# last 7 days before the request; non-churners get a matched pseudo request day drawn from the churners' request days
a_days = dd[G == A].to_numpy()
pseudo = pd.Series(rng.choice(a_days, len(G)), index=G.index).where(G != A, dd)
ev["ref"] = ev.user_id.map(pseudo)
w = ev[(ev.day_n >= ev.ref - 7) & (ev.day_n <= ev.ref - 1)]
last = rank(rates(w, n_g), "b [LAST 7 DAYS BEFORE THE REQUEST, request day excluded; others at the same days after joining]")
first.to_csv("profile45_first2weeks.csv"); last.to_csv("profile45_last7days.csv")

# ---------- 3. other touchpoints before the request (A) / matched day (others) ----------
rows = []
Dall = D.copy(); Dall["group"] = Dall.user_id.map(G)
for f_, cols in [("tk_F.pkl", ["ticket_count", "ticket_service", "ticket_delivery", "ticket_billing", "ticket_return", "ticket_escalation"]),
                 ("nps_F.pkl", ["nps_responses", "nps_detractor", "nps_promoter"])]:
    Dall = Dall.merge(pd.read_pickle(f_)[["user_id", "scoring_day"] + cols], on=["user_id", "scoring_day"], how="left")
on = pd.read_pickle("onb_F.pkl"); Dall = Dall.merge(on, on=["user_id", "scoring_day"], how="left")
for s_ in [14, 28]:
    x = Dall[(Dall.scoring_day == s_) & Dall.group.isin(grp3)]
    if s_ == 28:
        x = x[(x.group != A) | (x.user_id.map(dd) >= 28)]
    for col, label in [("concern_submitted", "service request raised"), ("concern_open_at_S", "service request still open"),
                       ("ticket_count", "any support ticket"), ("ticket_service", "service ticket"), ("ticket_delivery", "delivery ticket"),
                       ("ticket_billing", "billing / renewal ticket"), ("ticket_return", "'how do I return' ticket"),
                       ("nps_responses", "answered NPS"), ("nps_detractor", "NPS detractor (1-6)"), ("nps_promoter", "NPS promoter (9-10)"),
                       ("deliv_reschedules", "delivery rescheduled"), ("deliv_awaiting_stock", "waited for stock"),
                       ("upsell_orders_before_S", "ordered more after joining"), ("autopay_renewal_events", "autopay / renewal pages"),
                       ("return_flow_events", "return pages visited"), ("dues_events", "dues pages visited"),
                       ("shopping_events", "shopping events"), ("tenure_extension_events", "tenure check / extension")]:
        if col in x:
            r_ = x.groupby("group")[col].apply(lambda v: 100 * (v > 0).mean()).reindex(grp3)
            rows.append({"by scoring day": s_, "touchpoint (before that day)": label, **r_.round(1).to_dict(), "A vs C": round(r_[A] / max(r_[Cc], 0.05), 2)})
T = pd.DataFrame(rows)
print("3. TOUCHPOINTS before day 14 / day 28 (% of customers; day-28 group A = churners still active on day 28):")
print(T.to_string(index=False))
T.to_csv("profile45_touchpoints.csv", index=False)
