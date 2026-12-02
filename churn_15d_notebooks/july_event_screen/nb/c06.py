# =============================================================================
#  EVENT SCREEN: every event, churners vs stayers (run the events cell first)
#    kind       message we sent (SMS / email / push delivered) | response to our message (opened / clicked) | customer action
#    family     first matching rule in FAMILIES (event names are matched by the words listed); 'circular' families are part
#               of leaving itself (return flow, dues settlement), so they show the decision, not a cause
#    columns    churner_% / stayer_%    % of the group who did the event at least once in their matched window
#               diff_pp                 churner_% - stayer_% (percentage points)
#               lift                    churner_% / stayer_%  (above 1 = more typical of churners)
#               churn_if_done_%         of the customers who did it, % who are churners (base: churn share of all compared)
#               times_* / days_*        mean times and mean days per customer who did it
#               first_day_*             median day after joining of the first time
#               days_before_request_churner  churners: median days from the first time to their request (small = on the way out)
#               early_*                 same %, without the last LATE_DAYS days of each window
#               p / q                   two-sided two-proportion z-test; q = Benjamini-Hochberg over all events (q < 0.05 =
#                                       unlikely to be chance even after testing every event)
#               signal                  churner-leaning / stayer-leaning (q < 0.05), 'only in the last 14 days' (churner-leaning
#                                       overall but not in the early view), no difference, too rare (< MIN_DOERS customers)
# =============================================================================
from math import erfc, sqrt

MESSAGES = ["SMS Sent", "Email Delivered", "Notification Received Android", "Notification Received iOS"]
RESPONSES = ["Email Opened", "Notification Clicked Android", "Notification Clicked iOS"]
FAMILIES = [   # (family, words): an event belongs to the first family with a word in its name
    ("messages we sent", MESSAGES),
    ("response to our message", RESPONSES),
    ("UNLMTD (other product)", ["UNLMTD", "Unlmtd"]),
    ("service request", ["Product Issue", "Product Concern", "Complaint", "Service Request"]),
    ("swap / upgrade", ["Swap"]),
    ("autopay switch-off (ACM)", ["ACM "]),
    ("autopay pitch / settings", ["Autopay", "autopay"]),
    ("return flow (circular)", ["Return Products", "Return Reason", "Return Settlements", "Return Slot", "Return Success", "Returns ",
                                "Retention Pitch", "TTO Pitch", "TTO - Pitch", "Return Cancellation", "Cancel Return"]),
    ("plan / order cancellation", ["Cancellation", "Canceled Products", "Cancelled Products", "Order Cancel", "Retry Cancelation",
                                   "PDC", "pdc_", "Multi Plan Decision"]),
    ("dispute / query", ["Dispute", "Disputable", "dispute", "Query", "query"]),
    ("dues / outstanding (circular)", ["Outstanding", "Pay Now"]),
    ("renewal", ["Renewal", "RO Item"]),
    ("payments / invoices / refunds", ["Payment", "Payments", "Invoice", "Refund"]),
    ("tenure change", ["Min Tenure", "Tenure changed", "Bulk Tenure"]),
    ("buy-out / merge (TTO, CTD)", ["TTO", "CTD Merger"]),
    ("address / map / relocation", ["Address Selection", "Map Page", "Relocation"]),
    ("help / chatbot / FAQ", ["Help Centre", "Chatbot", "FAQ", "Info Bottomsheet"]),
    ("delivery / scheduling", ["Delayed Delivery", "SFD", "Priority Delivery", "Tracking Details"]),
    ("KYC / verification", ["KYC", "Kyc", "Aadhaar", "DigiLocker", "Pan ", "Pan number", "EPFO", "Hyperverge", "HyperKYC", "Credit check",
                            "CriminalRisk", "criminal_risk", "Field Match", "check_age", "name_match", "parent_student", "verify_company",
                            "Work Domain", "B2b_occupation", "Name popup", "Email Verification"]),
    ("login / account", ["Login", "OTP", "Logout", "Account Deletion"]),
    ("bundle break", ["bundle_break"]),
    ("orders / subscription view", ["My Subscription", "Subscription", "My Orders", "Order Details"]),
    ("care / add-ons (VAS)", ["VAS"]),
    ("referral", ["Refer"]),
    ("surveys / reviews", ["Survey", "App Review", "PCID"]),
    ("video", ["Video"]),
    ("shopping / checkout", ["PDP", "PLP", "Cart", "Product Added", "Variant", "Search", "Offers and Discounts", "Coupon", "Order Placed",
                             "Order Summary", "City Selected", "Upsell Scratch", "Wishlist"]),
    ("home / app open", ["App/Site Opened", "Home Page", "Widget"]),
]
CIRCULAR = ["return flow (circular)", "dues / outstanding (circular)"]


def family_of(event):
    for fam, words in FAMILIES:
        if any(w in event for w in words):
            return fam
    return "other"


def ztest(x1, n1, x2, n2):
    """Two-sided two-proportion z-test p-value."""
    p = (x1 + x2) / (n1 + n2)
    se = sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
    return erfc(abs(x1 / n1 - x2 / n2) / se / sqrt(2)) if se > 0 else 1.0


def bh(p):
    """Benjamini-Hochberg q-values."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.minimum(q, 1)
    return out


nC, nS = N["churner"], N["stayer"]
nCe, nSe = N_EARLY.get("churner", 0), N_EARLY.get("stayer", 0)
g = UE.groupby(["event", "group"])
doers = g["user_id"].nunique().unstack(fill_value=0).reindex(columns=["churner", "stayer"], fill_value=0)
early_doers = UE[UE["early"]].groupby(["event", "group"])["user_id"].nunique().unstack(fill_value=0) \
    .reindex(index=doers.index, columns=["churner", "stayer"], fill_value=0)
times = g["times"].mean().unstack().reindex(columns=["churner", "stayer"])
days = g["days"].mean().unstack().reindex(columns=["churner", "stayer"])
first = g["first_day"].median().unstack().reindex(columns=["churner", "stayer"])

S = pd.DataFrame(index=doers.index)
S["kind"] = np.where(S.index.isin(MESSAGES), "message we sent", np.where(S.index.isin(RESPONSES), "response to our message", "customer action"))
S["family"] = S.index.map(family_of)
S["churners_did"], S["stayers_did"] = doers["churner"], doers["stayer"]
S["churner_%"] = (doers["churner"] / nC * 100).round(2)
S["stayer_%"] = (doers["stayer"] / nS * 100).round(2)
S["diff_pp"] = (S["churner_%"] - S["stayer_%"]).round(2)
S["lift"] = (S["churner_%"] / S["stayer_%"].replace(0, np.nan)).round(2)
S["churn_if_done_%"] = (doers["churner"] / (doers["churner"] + doers["stayer"]) * 100).round(1)
S["times_churner"], S["times_stayer"] = times["churner"].round(1), times["stayer"].round(1)
S["days_churner"], S["days_stayer"] = days["churner"].round(1), days["stayer"].round(1)
S["first_day_churner"], S["first_day_stayer"] = first["churner"], first["stayer"]
uc = UE[UE["group"] == "churner"].merge(K[["user_id", "end_n"]], on="user_id")
S["days_before_request_churner"] = (uc["end_n"] - uc["first_day"]).groupby(uc["event"]).median().reindex(S.index)
S["early_churner_%"] = (early_doers["churner"] / max(nCe, 1) * 100).round(2)
S["early_stayer_%"] = (early_doers["stayer"] / max(nSe, 1) * 100).round(2)
S["early_lift"] = (S["early_churner_%"] / S["early_stayer_%"].replace(0, np.nan)).round(2)
S["p"] = [ztest(a, nC, b, nS) for a, b in zip(doers["churner"], doers["stayer"])]
S["q"] = bh(S["p"])
S["early_q"] = bh([ztest(a, nCe, b, nSe) for a, b in zip(early_doers["churner"], early_doers["stayer"])])
rare = (S["churners_did"] + S["stayers_did"]) < MIN_DOERS
S["signal"] = np.select(
    [rare,
     (S["q"] < 0.05) & (S["diff_pp"] > 0) & ((S["early_q"] >= 0.05) | (S["early_lift"] < 1.1)),
     (S["q"] < 0.05) & (S["diff_pp"] > 0),
     (S["q"] < 0.05) & (S["diff_pp"] < 0)],
    ["too rare", f"churner-leaning, only in the last {LATE_DAYS} days", "churner-leaning", "stayer-leaning"], "no difference")
S["circular"] = S["family"].isin(CIRCULAR)
SCREEN = S.sort_values(["signal", "diff_pp"], ascending=[True, False])

base = nC / (nC + nS) * 100
print(f"{len(S)} events screened | churners {nC:,}, stayers {nS:,} | base churn share {base:.1f}% | early view: {nCe:,} / {nSe:,}")
print(S["signal"].value_counts().to_string())
print(pd.crosstab(S["family"], S["signal"]).to_string())
