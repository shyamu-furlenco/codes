"""Builds the datasets of the 'Tech Tickets to Churn' page from th/tickets_enriched.pkl (tech_all linked to customers, Kapture and
full-exit churn requests; see tickets.sql / base.sql) and th/base.csv. Aggregates only, no personal data."""
import json, numpy as np, pandas as pd
CODE = open(__file__).read()
d = pd.read_pickle("th/tickets_enriched.pkl")
exec(open("th/themes.py").read().split("th_of =")[0].split("THEME =", 1)[0])  # imports only
THEME = {}
exec("THEME = " + open("th/themes.py").read().split("THEME = ", 1)[1].split("\nth_of", 1)[0])
th_of = {it: t for t, its in THEME.items() for it in its}
d["theme"] = d.issue_type.map(th_of).fillna("Other / internal tools")
END = str(d.data_end.iloc[0].date())
meta = [{"label": "make_dash.py", "value": CODE, "type": "code", "lang": "python"},
        {"label": "Input", "value": "furlenco_analytics.default.tech_all + furlenco_silver.panem_evolve.users + groot.kapture_tickets + furlenco_gold.analytics.rental_churn_query (full exits), data to " + END}]
def save(name, rows):
    json.dump({"rows": rows, "meta": meta}, open(f"th/dash/{name}.json", "w"))
    print(name, len(rows))
pop = d[(d.stage == "3 renting, not leaving") & d.ok30].sort_values("T").drop_duplicates("user_id")   # one row per customer: first ticket
k30, n30, e30 = int(pop.churn30.sum()), len(pop), float(pop.p30.mean())
# 1. funnel
steps = [("Tech tickets raised", len(d), "tickets"),
         ("Linked to a customer", int(d.user_id.notna().sum()), "tickets"),
         ("Customer was renting", int(((d.user_id.notna()) & (d.active_items > 0)).sum()), "tickets"),
         ("Not already leaving", int((d.stage == "3 renting, not leaving").sum()), "tickets"),
         ("Customers with 30 days of follow-up", n30, "customers"),
         ("Asked to leave within 30 days", k30, "customers")]
rows = []
for i, (s, n, u) in enumerate(steps):
    rows.append({"step": i + 1, "stage": s, "count": n, "unit": u, "pct_of_previous": None if i == 0 else round(100 * n / steps[i - 1][1], 1),
                 "pct_of_first": round(100 * n / steps[0][1], 1)})
rows.append({"step": 7, "stage": "Expected to leave (similar customers)", "count": int(round(e30 * n30)), "unit": "customers",
             "pct_of_previous": round(100 * e30, 1), "pct_of_first": None})
save("funnel", rows)
# 2. flow: team -> theme -> outcome, customers renting and not leaving
pop["outcome"] = np.select([pop.days_to_req <= 7, pop.days_to_req < 30], ["Left within 7 days", "Left in 8-30 days"], "Still renting after 30 days")
pop["team_g"] = pop.team.fillna("Other").str.replace("&amp;", "&", regex=False)
pop.loc[~pop.team_g.isin(["Customer Exp", "Collections", "Escalations Team", "OCC"]), "team_g"] = "Other teams"
pop["theme_g"] = pop.theme.where(pop.theme.isin(["Billing / payment / outstanding", "Renewal", "Refund", "App / ordering / order status",
                                                  "Return intent (couldn't raise a return)", "Fulfilment / warehouse / delivery",
                                                  "Swap / replacement / relocation / TTO"]), "Other issues")
f1 = pop.groupby(["team_g", "theme_g"]).size().reset_index(name="value").rename(columns={"team_g": "source", "theme_g": "target"}).assign(stage="team to issue")
f2 = pop.groupby(["theme_g", "outcome"]).size().reset_index(name="value").rename(columns={"theme_g": "source", "outcome": "target"}).assign(stage="issue to outcome")
save("flow", pd.concat([f1, f2]).to_dict("records"))
# 3. themes
def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(100 * (c - h), 1), round(100 * (c + h), 1)
rows = []
for t, x in d.groupby("theme"):
    y = x[(x.stage == "3 renting, not leaving") & x.ok30].sort_values("T").drop_duplicates("user_id")
    if len(y) < 30: continue
    k, n = int(y.churn30.sum()), len(y); lo, hi = wilson(k, n); e = 100 * y.p30.mean()
    rows.append({"theme": t, "tickets": len(x), "renting_not_leaving_pct": round(100 * (x.stage == "3 renting, not leaving").mean(), 1), "customers": n,
                 "left_30d": k, "churn_pct": round(100 * k / n, 1), "ci_low": lo, "ci_high": hi, "expected_pct": round(e, 1), "x_expected": round(100 * k / n / e, 2)})
save("themes", sorted(rows, key=lambda r: -r["x_expected"]))
# 4. fix speed (return-intent tickets left out)
y = pop[pop.theme != "Return intent (couldn't raise a return)"]
order = ["< 1 day", "1-2 days", "3-7 days", "8+ days", "rejected"]
rows = []
for s in order:
    x = y[y.resolution == s]; k, n = int(x.churn30.sum()), len(x); lo, hi = wilson(k, n); e = 100 * x.p30.mean()
    rows.append({"fix_time": s, "customers": n, "left_30d": k, "churn_pct": round(100 * k / n, 1), "ci_low": lo, "ci_high": hi,
                 "expected_pct": round(e, 1), "x_expected": round(100 * k / n / e, 2)})
save("speed", rows)
# 5. tenure
rows = []
for s in ["0-3m", "3-6m", "6-12m", "12m+"]:
    x = pop[pop.tenure == s]; k, n = int(x.churn30.sum()), len(x); lo, hi = wilson(k, n); e = 100 * x.p30.mean()
    rows.append({"tenure": s, "customers": n, "left_30d": k, "churn_pct": round(100 * k / n, 1), "ci_low": lo, "ci_high": hi,
                 "expected_pct": round(e, 1), "x_expected": round(100 * k / n / e, 2)})
save("tenure", rows)
# 6. timing: days from ticket to the exit request, among those who left within 30 days
ch = pop[pop.churn30 == 1]
bins = [("Same day", 0, 0), ("1-7 days", 1, 7), ("8-14 days", 8, 14), ("15-29 days", 15, 29)]
save("timing", [{"days_after_ticket": l, "customers": int(ch.days_to_req.between(a, b).sum())} for l, a, b in bins])
print("overall", k30, n30, round(100 * k30 / n30, 1), round(100 * e30, 1))
