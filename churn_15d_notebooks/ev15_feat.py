"""Candidate behaviour groups for the 15-day model, as of scoring day S (event before S AND exported before S)."""
import pandas as pd
FAM15 = {
    "help_dispute": ["FAQ Page Opened", "Raise a Query", "Dispute enrichment selection page Opened", "Dispute enrichment proceed CTA clicked",
                     "Dispute list proceed tapped", "Dispute Enrichment Selection Screen Loaded", "Invoice FAQ Opened"],
    "buyout_pricing": ["TTO Product Selection Loaded", "TTO Product Selected", "TTO Offers and Discounts Page Opened", "TTO Offers and Discounts Applied",
                       "TTO Proceed to Checkout"],
    "renewal_offers": ["Renewal Offers Applied", "Renewal Offers Removed"],
    "bundle_break": ["bundle_break_sheet_shown", "bundle_break_confirmed", "bundle_break_abandoned"],
    "autopay_off": ["ACM End Mandate status screen loaded", "Autopay Renewals KM bottom sheet - Switch to manual payments"],
    "refunds": ["Refunds List View Page Opened", "Refunds List View Page LOB Filter Interacted", "Refund Details Page Opened",
                "Refunds List View Page View Details CTA Tapped", "Refund Tracking Details Opened"],
    "renewal_commit": ["Renewal Tenure Selected", "Products Selected for Renewal", "Renewal Summary Page Opened"],
    "autopay_accept": ["Autopay Pitch Accepted", "ACM Renew Mandates cta clicked"],
    "plan_merge": ["CTD Merger Screen Opened", "CTD Merger Prorated click Item Card", "CTD Merger Details Toggle Clicked", "CTD Merger Back Button Clicked"],
    "care_addon": ["VAS Edit Page Opened", "VAS Products Confirmed", "VAS FOMO page Opened", "VAS Covered Details Opened", "Renewal VAS Products Confirmed"]}
def ev15_features(D, never=999):
    keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"}).drop_duplicates()
    fam_of = {e: f for f, evs in FAM15.items() for e in evs}
    e = pd.read_csv("ja2/events15_new.csv"); e["family"] = e["event"].map(fam_of)
    x = e.merge(keys, on="user_id"); x = x[(x.day_n < x.S) & (x.avail_n < x.S)]
    F = pd.DataFrame(index=pd.MultiIndex.from_frame(keys))
    for f in FAM15:
        xf = x[x.family == f]
        F[f"{f}_events"] = xf.groupby(["user_id", "S"]).n.sum()
        F[f"{f}_days_since_last"] = (xf.S - xf.day_n).groupby([xf.user_id, xf.S]).min()
    for col in F: F[col] = F[col].fillna(never if col.endswith("days_since_last") else 0)
    return F.astype(int).reset_index().rename(columns={"S": "scoring_day"})
if __name__ == "__main__":
    D = pd.read_pickle("diag_D.pkl"); F = ev15_features(D); F.to_pickle("ev15_F.pkl")
    m = D[["user_id", "scoring_day", "churn_next15"]].merge(F, on=["user_id", "scoring_day"])
    print(len(F)); print(pd.DataFrame({f: [round(100 * (m[f"{f}_events"] > 0)[m.churn_next15 == 1].mean(), 2), round(100 * (m[f"{f}_events"] > 0)[m.churn_next15 == 0].mean(), 2),
          round(100 * m.churn_next15[m[f"{f}_events"] > 0].mean(), 2)] for f in FAM15}, index=["% of churn rows", "% of other rows", "churn rate if done %"]).T.to_string())
