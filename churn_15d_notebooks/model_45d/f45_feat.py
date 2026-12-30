"""New features for the 45-day target, all as of the scoring day S (done AND exported before S; IST days after joining)."""
import numpy as np, pandas as pd
FAMILIES = {
    "help_exit": ["FAQ Page Opened", "Raise a Query", "Dispute enrichment selection page Opened", "Dispute enrichment proceed CTA clicked",
                  "Return Cancellation Enrichment Page Opened", "Outstanding Settlements Success"],
    "address": ["Address Selection Page Opened"],
    "renewal_browse": ["Renewal Summary Page Opened", "Products Selected for Renewal", "Renewal Tenure Selected"],
    "vas": ["VAS Edit Page Opened", "VAS Products Confirmed"],
    "account": ["My Invoices Page Opened", "Subscription Services Bottomsheet Opened"],
    "refunds": ["Refunds List View Page Opened", "Refunds List View Page LOB Filter Interacted"]}
APPLIANCES = ["Washing Machine", "Refrigerator", "Livpure Water Purifier", "Drink Prime", "TV", "Microwave", "Air Conditioner", "Water Purifier"]


def new_features(D, never=999):
    keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"}); idx = pd.MultiIndex.from_frame(keys)
    fam_of = {e: f for f, evs in FAMILIES.items() for e in evs}
    e = pd.read_csv("ja2/events_new.csv"); e["family"] = e["event"].map(fam_of)
    x = e.merge(keys, on="user_id"); x = x[(x["day_n"] < x["S"]) & (x["avail_n"] < x["S"])]
    F = pd.DataFrame(index=idx)
    for f in FAMILIES:
        xf = x[x["family"] == f]
        F[f"{f}_events"] = xf.groupby(["user_id", "S"])["n"].sum()
        F[f"{f}_days_since_last"] = (xf["S"] - xf["day_n"]).groupby([xf["user_id"], xf["S"]]).min()
    # product mix at joining (items delivered or activated within 3 days of joining)
    c = pd.read_csv("ja2/join_categories.csv")
    p = c.assign(app=c["category"].isin(APPLIANCES) * c["items"], mb=c["category"].isin(["Mattress", "Bed"]) * c["items"]).groupby("user_id").agg(
        mix_appliance_items=("app", "sum"), mix_mattress_bed_items=("mb", "sum"), mix_categories=("category", "nunique"))
    p["mix_furniture_only"] = (p["mix_appliance_items"] == 0).astype(int)
    F = F.reset_index().merge(p, left_on="user_id", right_index=True, how="left").set_index(["user_id", "S"])
    for col in F:
        F[col] = F[col].fillna(never if col.endswith("days_since_last") else 0)
    return F.reindex(idx).astype(int).reset_index(drop=True)
