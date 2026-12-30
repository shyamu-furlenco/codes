import numpy as np, pandas as pd
pd.set_option("display.width", 250)
d = pd.read_pickle("th/tickets_enriched.pkl"); b = pd.read_csv("th/base.csv")
THEME = {
 "Return intent (couldn't raise a return)": ["Unable to raise a return"],
 "Billing / payment / outstanding": ["Others- Payment Related", "Incorrect Outstanding", "Unable To Make Payment", "Others Money And Finance Related", "Invoice Issue",
                                     "Some Payment Option is Not available", "Renewal Payment Not Reflecting/Applied"],
 "Refund": ["Refund"],
 "Renewal": ["Unable to Renew", "Others- Renewal / Order  Related"],
 "App / ordering / order status": ["App Issue Furlenco App", "Can't Place an Order", "Unable to Place new Order", "Order/item status issue", "Referral Issue"],
 "Swap / replacement / relocation / TTO": ["UNLMTD SWAP", "Unable to SWAP- Rent", "SWAP Issue Rent", "Unable to Create Replacement", "Unable to Relocate", "TTO- Terminate to own",
                                           "Unable to Cancel (order/return/pickup/swap/replacement)"],
 "Fulfilment / warehouse / delivery": ["Warehouse Issue", "AWB / Labeling Issue", "Marking Issues", "Fulfillment Issues", "Others Fulfillment, Warehouse & Schedule", "Shutters Issue", "PCID"],
 "KYC": ["KYC Issue"],
 "UNLMTD other": ["UNLMTD- Others", "UNLMTD- Add Product is not working", "UNLMTD Wrong Plan Status"]}
th_of = {it: t for t, its in THEME.items() for it in its}
d["theme"] = d.issue_type.map(th_of).fillna("Other / internal tools")
def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (c - h), 100 * (c + h)
rows = []
for t, x in list(d.groupby("theme")) + [("ALL", d), ("ALL except return intent", d[d.theme != "Return intent (couldn't raise a return)"])]:
    y = x[(x.stage == "3 renting, not leaving") & x.ok30].sort_values("T").drop_duplicates("user_id")
    k, n = int(y.churn30.sum()), len(y); lo, hi = wilson(k, n); e = 100 * y.p30.mean() if n else np.nan
    ch = y[y.churn30 == 1]
    rows.append({"theme": t, "tickets": len(x), "% from customers renting & not leaving": round(100 * (x.stage == "3 renting, not leaving").mean()),
                 "customers": n, "left within 30d": k, "churn 30d %": round(100 * k / n, 1) if n else np.nan, "95% range": f"{lo:.1f}-{hi:.1f}",
                 "expected %": round(e, 1), "x expected": round(100 * k / n / e, 2) if n else np.nan,
                 "median days ticket -> request": float(ch.days_to_req.median()) if len(ch) else np.nan})
T = pd.DataFrame(rows).sort_values("x expected", ascending=False); print(T.to_string(index=False)); T.to_csv("th/themes.csv", index=False)
# reverse view: of all churners after a 'renting & not leaving' state, how many had a tech ticket in the 30 days before their request
base_churners = b[b.R <= "2026-09-15"].req30.sum()
tk_churners = d[(d.stage == "3 renting, not leaving") & d.ok30 & (d.churn30 == 1)].user_id.nunique()
print(f"\nchurn requests within 30 days of a 15th-of-month snapshot (Mar-Sep, all active customers): {base_churners:,}; "
      f"customers who left within 30 days of a tech ticket (Mar-early Oct): {tk_churners}")
# resolution speed among renting & not leaving, excluding return intent
y = d[(d.stage == "3 renting, not leaving") & d.ok30 & (d.theme != "Return intent (couldn't raise a return)")].sort_values("T").drop_duplicates("user_id")
r = y.groupby("resolution").agg(customers=("churn30", "size"), churn30=("churn30", "mean"), exp=("p30", "mean"))
r["x expected"] = (r.churn30 / r.exp).round(2); r["churn30"] = (100 * r.churn30).round(1); r["exp"] = (100 * r.exp).round(1); print("\nresolution speed (excluding return intent):"); print(r.to_string())
