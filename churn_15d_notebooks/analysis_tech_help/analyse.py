import numpy as np, pandas as pd
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 60)
d = pd.read_csv("th/tickets.csv"); b = pd.read_csv("th/base.csv")
for c in ["created_ts", "resolved_ts", "closed_ts", "rejected_ts", "first_start", "next_req", "prev_req", "prev_pickup", "data_end"]:
    d[c] = pd.to_datetime(d[c], errors="coerce")
d["T"] = d.created_ts.dt.normalize(); END = d.data_end.iloc[0]
d["month"] = d["T"].dt.strftime("%Y-%m")
# where the customer stood when the ticket was raised
d["days_since_prev_req"] = (d["T"] - d.prev_req).dt.days
d["stage"] = np.select([d.user_id.isna(), d.active_items == 0, d.days_since_prev_req <= 45],
                       ["0 no customer match", "1 not renting at ticket time", "2 renting, already asked to leave"], "3 renting, not leaving")
d["days_to_req"] = (d.next_req - d["T"]).dt.days
d["tenure"] = pd.cut((d["T"] - d.first_start).dt.days, [-1e9, 89, 179, 364, 1e9], labels=["0-3m", "3-6m", "6-12m", "12m+"]).astype(str)
d["unlmtd"] = (d.active_unlmtd > 0).astype(int)
# expected rate from the baseline (same month, tenure band, product)
b["base_n"] = b.active - b.already_leaving; b["month"] = b.R.str[:7]
for h in (30, 90):
    b[f"p{h}"] = b[f"req{h}"] / b.base_n
d = d.merge(b[["month", "unlmtd", "tenure", "p30", "p90"]], on=["month", "unlmtd", "tenure"], how="left")
# follow-up complete: window + 30 days for pickups to be recorded
d["ok30"] = d["T"] + pd.Timedelta(days=60) <= END; d["ok90"] = d["T"] + pd.Timedelta(days=120) <= END
d["churn30"] = (d.days_to_req < 30).astype(int); d["churn90"] = (d.days_to_req < 90).astype(int); d["sameday"] = (d.days_to_req == 0).astype(int)
# resolution
d["done_ts"] = d[["resolved_ts", "closed_ts"]].min(axis=1)
rt = (d.done_ts - d.created_ts).dt.total_seconds() / 86400
d["resolution"] = np.select([d.status.isin(["rejected"]), d.done_ts.isna(), rt < 1, rt < 3, rt < 8], ["rejected", "not resolved yet", "< 1 day", "1-2 days", "3-7 days"], "8+ days")
med = d.medium.fillna("not given")
d["medium_g"] = np.select([med.eq("not given"), med.str.contains("All mediums") | (med.str.count(",") >= 1), med.str.contains("Android"), med.str.contains("IOS"), med.str.contains("Web")],
                          ["not given", "several / all", "Android app", "iOS app", "web"], "other")
d["reopened"] = d.reopened.astype(str).str.lower().map({"true": "reopened", "false": "not reopened"})
d["escalation"] = d.escalation.astype(str).map({"1": "escalated", "0": "not escalated"})
d.to_pickle("th/tickets_enriched.pkl")

def summary(df, by, min_cust=1):
    """Per group: tickets, stage mix; among 'renting, not leaving' customers (first ticket per customer in the group): churn vs expected."""
    rows = []
    for g, x in df.groupby(by, dropna=False):
        s = x.stage.value_counts(normalize=True).mul(100)
        y = x[x.stage == "3 renting, not leaving"].sort_values("T").drop_duplicates("user_id")
        y30, y90 = y[y.ok30], y[y.ok90]
        r = {by if isinstance(by, str) else " > ".join(by): g if isinstance(by, str) else " > ".join(map(str, g)), "tickets": len(x),
             "% renting & not leaving": round(s.get("3 renting, not leaving", 0), 0), "% already asked to leave": round(s.get("2 renting, already asked to leave", 0), 0),
             "% not renting": round(s.get("1 not renting at ticket time", 0), 0), "% no match": round(s.get("0 no customer match", 0), 0),
             "customers (30d)": len(y30), "churn 30d %": round(100 * y30.churn30.mean(), 1) if len(y30) else np.nan,
             "expected 30d %": round(100 * y30.p30.mean(), 1) if len(y30) else np.nan,
             "x expected 30d": round(y30.churn30.mean() / y30.p30.mean(), 2) if len(y30) and y30.p30.mean() > 0 else np.nan,
             "same-day %": round(100 * y30.sameday.mean(), 1) if len(y30) else np.nan,
             "customers (90d)": len(y90), "churn 90d %": round(100 * y90.churn90.mean(), 1) if len(y90) else np.nan,
             "x expected 90d": round(y90.churn90.mean() / y90.p90.mean(), 2) if len(y90) and y90.p90.mean() > 0 else np.nan}
        rows.append(r)
    out = pd.DataFrame(rows)
    return out[out["customers (30d)"] >= min_cust].sort_values("tickets", ascending=False)

sections = {"ALL TICKETS": "all", "VERTICAL": "vertical", "TEAM": "team", "ISSUE TYPE": "issue_type", "PRIORITY": "priority", "ESCALATION": "escalation",
            "STATUS": "status", "RESOLUTION": "resolution", "REOPENED": "reopened", "MEDIUM": "medium_g", "MONTH RAISED": "month",
            "CUSTOMER TENURE AT TICKET": "tenure", "KAPTURE L1": "dispL1", "KAPTURE L2": "dispL2", "KAPTURE L3": "dispL3", "KAPTURE L4": "dispL4"}
d["all"] = "all tickets"
res = {}
for name, col in sections.items():
    x = d if not col.startswith("disp") else d[d.kapture_link == "linked"]
    res[name] = summary(x, col)
res["TEAM > ISSUE TYPE"] = summary(d, ["team", "issue_type"], min_cust=1)
res["VERTICAL > TEAM > ISSUE TYPE"] = summary(d, ["vertical", "team", "issue_type"], min_cust=1)
with pd.ExcelWriter("th/tech_help_churn.xlsx") as w:
    for name, t in res.items():
        t.to_excel(w, sheet_name=name[:31], index=False)
for name in ["ALL TICKETS", "VERTICAL", "TEAM", "PRIORITY", "ESCALATION", "STATUS", "RESOLUTION", "REOPENED", "MEDIUM", "CUSTOMER TENURE AT TICKET", "MONTH RAISED"]:
    print(f"\n===== {name}"); print(res[name].to_string(index=False))
print("\n===== ISSUE TYPE"); print(res["ISSUE TYPE"].to_string(index=False))
for name in ["KAPTURE L1", "KAPTURE L2", "KAPTURE L3"]:
    print(f"\n===== {name} (linked tickets only)"); print(res[name][res[name]["tickets"] >= 10].to_string(index=False))
d.stage.value_counts().sort_index().to_csv("th/stage.csv")
print("\nstage:", d.stage.value_counts().sort_index().to_dict(), "| ok30 tickets:", int(d.ok30.sum()), "| ok90:", int(d.ok90.sum()), "| data end", END.date())
