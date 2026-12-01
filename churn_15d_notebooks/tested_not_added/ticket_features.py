import numpy as np, pandas as pd
ESC = ["Grievance", "CEO Escalation", "CXO/Leadership Escalation", "Consumer Forum", "Store Escalation", "Playstore review", "Apple Appstore",
       "Linkedin", "Instagram", "Facebook", "Social Media Email Interaction", "Twitter"]
def ticket_features(D, path="ja2/tickets.csv", never=999):
    t = pd.read_csv(path, parse_dates=["createDate"]); t = t[t["status"] != "Junk"]
    acq = D.drop_duplicates("user_id").set_index("user_id")["acquired"]
    t = t[t["user_id"].isin(acq.index)].copy(); t["day_n"] = (t["createDate"] - t["user_id"].map(acq)).dt.days
    t["grp"] = np.select([t.d3.eq("Returns"), t.d3.eq("Repair / Service / Replacement"), t.d3.isin(["Fulfilment", "Scheduling"]),
                          t.d3.isin(["Renewal", "Billing", "Refunds", "Collection"])], ["return", "service", "delivery", "billing"], "other")
    t["esc"] = t["d1"].isin(ESC)
    keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"})
    x = t.merge(keys, on="user_id"); x = x[(x["day_n"] < x["S"]) & (x["day_n"] >= -30)]
    g = lambda m: x[m].groupby(["user_id", "S"]).size()
    F = pd.DataFrame({"ticket_count": g(x["day_n"] > -999), "ticket_return": g(x["grp"] == "return"), "ticket_service": g(x["grp"] == "service"),
                      "ticket_delivery": g(x["grp"] == "delivery"), "ticket_billing": g(x["grp"] == "billing"), "ticket_escalation": g(x["esc"]),
                      "ticket_days_since_last": (x["S"] - x["day_n"]).groupby([x["user_id"], x["S"]]).min()})
    F = F.reindex(pd.MultiIndex.from_frame(keys))
    F["ticket_days_since_last"] = F["ticket_days_since_last"].fillna(never)
    return F.fillna(0).astype(int).reset_index(drop=True)
