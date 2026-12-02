# =============================================================================
#  ACTIVITY TABLE: one row per customer, IST day and activity (pandas only; run the read cell first)
#    kind       behaviour = something the customer chose to do (order more, pay ahead, buy, upgrade, relocate)
#               payment   = how and when rent was paid (partly mechanical: anyone who stays keeps paying, so read these as
#                           "how they pay", not "what makes them stay")
#               service   = problems and contact (replacements, service requests, tickets)
#    from       first date the source holds data; an activity is compared only in windows that start on or after it
#    autopay on = a rental autopay mandate that was ever active (never-activated and cleanup ones left out) covers the day:
#                 from the day it was created to the day it was switched off (still on today = open-ended)
# =============================================================================
TICKET_GROUP = {"Repair / Service / Replacement": "service / repair", "Scheduling": "delivery / scheduling", "Fulfilment": "delivery / scheduling",
                "Renewal": "billing / renewal / refund", "Renewal ": "billing / renewal / refund", "Billing": "billing / renewal / refund",
                "Refunds": "billing / renewal / refund", "Collection": "billing / renewal / refund", "Returns": "returns",
                "Rent to own": "buy-out", "RENT TO OWN": "buy-out"}
ESCALATION = ["Grievance", "CEO Escalation", "CXO/Leadership Escalation", "Consumer Forum", "Store Escalation", "Playstore review",
              "Apple Appstore", "Google reviews", "Linkedin", "Instagram", "Facebook", "Social Media Email Interaction", "Twitter"]
ACTIVITIES = pd.DataFrame([
    # activity                              kind         from
    ("ordered more items (upsell)",         "behaviour", "2024-01-01"),
    ("paid ahead for 3+ months",            "behaviour", "2024-01-01"),
    ("paid ahead: 3 months",                "behaviour", "2024-01-01"),
    ("paid ahead: 6 months",                "behaviour", "2024-01-01"),
    ("paid ahead: 12 months",               "behaviour", "2024-01-01"),
    ("bought an item (buy-out)",            "behaviour", "2024-01-01"),
    ("upgraded / swapped an item",          "behaviour", "2026-02-04"),
    ("relocated with us",                   "behaviour", "2026-08-31"),
    ("renewed on autopay",                  "payment",   "2024-01-01"),
    ("renewed by paying manually",          "payment",   "2024-01-01"),
    ("had autopay on",                      "payment",   "2024-01-01"),
    ("switched autopay off",                "payment",   "2024-01-01"),
    ("missed a due date (went overdue)",    "payment",   "2024-01-01"),
    ("charged a late-payment fee",          "payment",   "2025-10-15"),
    ("raised a dues dispute",               "payment",   "2025-06-20"),
    ("had a product replaced",              "service",   "2024-01-01"),
    ("raised a service request",            "service",   "2025-09-29"),
    ("raised a ticket (any)",               "service",   "2024-10-01"),
    ("ticket: service / repair",            "service",   "2024-10-01"),
    ("ticket: delivery / scheduling",       "service",   "2024-10-01"),
    ("ticket: billing / renewal / refund",  "service",   "2024-10-01"),
    ("ticket: returns",                     "service",   "2024-10-01"),
    ("ticket: escalation / social media",   "service",   "2024-10-01"),
], columns=["activity", "kind", "from"]).assign(**{"from": lambda x: pd.to_datetime(x["from"])}).set_index("activity")

# ---- pandas from here ----
ev_parts = []
add = lambda df, name: ev_parts.append(df.assign(day=pd.to_datetime(df["day"]), activity=name)[["user_id", "day", "activity"]])
add(raw["upsell"], "ordered more items (upsell)")
add(raw["long_renewal"], "paid ahead for 3+ months")
for t in [3, 6, 12]:              # a 6- or 12-month prepay makes leaving soon almost impossible: read those as commitment, not a cause
    add(raw["long_renewal"][raw["long_renewal"]["tenure_in_months"] == t], f"paid ahead: {t} months")
add(raw["buyout"], "bought an item (buy-out)")
add(raw["swap"], "upgraded / swapped an item")
add(raw["relocation"], "relocated with us")
add(raw["renewal"][raw["renewal"]["type"] == "AUTO_RENEWAL"], "renewed on autopay")
add(raw["renewal"][raw["renewal"]["type"] == "EXPLICIT_RENEWAL"], "renewed by paying manually")
add(raw["overdue"], "missed a due date (went overdue)")
add(raw["late_fee"], "charged a late-payment fee")
add(raw["dispute"], "raised a dues dispute")
add(raw["replacement"], "had a product replaced")
add(raw["concern"], "raised a service request")
tk = tickets.assign(group=tickets["dispL3"].map(TICKET_GROUP).fillna("other"))
add(tk, "raised a ticket (any)")
for g in ["service / repair", "delivery / scheduling", "billing / renewal / refund", "returns"]:
    add(tk[tk["group"] == g], f"ticket: {g}")
add(tk[tk["dispL1"].isin(ESCALATION)], "ticket: escalation / social media")
EV = pd.concat(ev_parts, ignore_index=True)
EV = EV[EV["user_id"].isin(acq.index)].drop_duplicates()
EV["day_n"] = (EV["day"] - EV["user_id"].map(acq)).dt.days

# autopay mandates as on/off spans (IST days after joining)
M = mandates[mandates["user_id"].isin(acq.index)].copy()
M = M[~M["status"].isin([0, 1, 4]) & (M["deactivation_agent"] != 7)]          # never active (new, initiated, rejected), cleanup
M["on_n"] = (ist_day(M["created_at"]) - M["user_id"].map(acq)).dt.days
M["off_n"] = (ist_day(M["deactivated_at"]) - M["user_id"].map(acq)).dt.days
M.loc[M["status"] == 2, "off_n"] = np.nan                                       # still active today
M["off_n"] = M["off_n"].fillna(10**6)
OFF = M[M["deactivation_agent"] == 0][["user_id", "off_n"]].rename(columns={"off_n": "day_n"})     # switched off by the customer
OFF = OFF[OFF["day_n"] < 10**6].assign(activity="switched autopay off")
EV = pd.concat([EV, OFF.assign(day=OFF["user_id"].map(acq) + pd.to_timedelta(OFF["day_n"], unit="D"))], ignore_index=True)

print(f"{len(EV):,} customer-day-activity rows for {EV['user_id'].nunique():,} customers; {len(M):,} autopay mandates that were active")
print(EV.groupby("activity")["user_id"].nunique().reindex(ACTIVITIES.index).rename("customers who ever did it").to_string())
