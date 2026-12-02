# =============================================================================
#  PART B (app): what long-stayers do in the app vs long-tenure leavers, in the APP_LOOKBACK_DAYS before the reference day
#    source   : MoEngage events (data from 27-Jun-2026), counted inside Spark per customer, event and IST day
#    left out : messages we sent (Email Delivered, SMS Sent, Notification Received ...): they measure our campaigns, not the customer
#    families : events grouped by name (first matching rule wins; see APP_FAMILIES). 'return flow' and 'dues / payments' are
#               CIRCULAR for leavers: those pages are how a customer leaves and settles, so they show the decision, not a cause
#    shares   : % of customers with at least one event of the family / event in the look-back (reference day left out)
# =============================================================================
MOE_EVENTS, MOE_USERS = "furlenco_silver.moengage.moengage_events", "furlenco_silver.moengage.moengage_users"
SYSTEM = ["Email Delivered", "SMS Sent", "Notification Received Android", "Notification Received iOS", "Email Bounced",
          "Email Dropped", "Email Sent", "Notification Received Web", "Email Unsubscribed", "Email Spam"]
APP_FAMILIES = [   # (family, words: an event belongs to the first family whose word appears in its name)
    ("return flow (circular)",   ["Return", "Retention Pitch", "TTO Pitch", "Returns Scratch"]),
    ("autopay switch-off flow",  ["ACM ", "end mandate"]),
    ("autopay pitch / toggle",   ["Autopay"]),
    ("dues / payments (circular)", ["Outstanding", "Pay Now", "Payment", "Payments", "Invoice", "Refund"]),
    ("renewal pages",            ["Renewal", "RO Item"]),
    ("tenure change",            ["Tenure"]),
    ("swap / upgrade",           ["Swap"]),
    ("buy-out / merge",          ["TTO", "CTD Merger", "Rent to Own"]),
    ("service request",          ["Product Issue", "Complaint"]),
    ("help / chatbot",           ["Help Centre", "Chatbot", "FAQ", "Info Bottomsheet"]),
    ("care / add-ons (VAS)",     ["VAS"]),
    ("referral",                 ["Refer"]),
    ("shopping",                 ["PDP", "PLP", "Cart", "Variant", "Product Added", "Order Summary", "Order Placed", "Search",
                                  "Offers and Discounts", "SFD Selection", "City Selected", "Catalogue", "Widget Clicked"]),
    ("surveys / reviews",        ["Survey", "App Review", "PCID"]),
    ("account / orders",         ["Subscription", "Order Details", "My Orders", "Address", "Map Page", "Login", "OTP", "Logout"]),
    ("app opened / home",        ["App/Site Opened", "Home Page"]),
]


def family_of(event):
    for fam, words in APP_FAMILIES:
        if any(w in event for w in words):
            return fam
    return "other"


app_from = d(pd.Timestamp(RECENT_FROM) - pd.Timedelta(days=APP_LOOKBACK_DAYS + 1))

# ---- spark reads ----
b_users = spark.createDataFrame(B[["user_id"]].astype("int64"))
moe_b = spark.table(MOE_USERS).select("moengage_user_id", "user_id").join(b_users, "user_id")
app = (spark.table(MOE_EVENTS).select("moengage_user_id", "event", "event_timestamp", "export_day")
       .filter((F.col("export_day") >= d(pd.Timestamp(app_from) - pd.Timedelta(days=1)))
               & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))) & (F.col("event_timestamp") >= app_from)
               & ~F.col("event").isin(SYSTEM))
       .join(moe_b, "moengage_user_id")
       .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
       .groupBy("user_id", "event", "day").agg(F.count("*").alias("n")).toPandas())

# ---- pandas from here ----
ap = app[~app["event"].isin(SYSTEM)].assign(day=lambda x: pd.to_datetime(x["day"])).merge(B[["user_id", "group", "ref_day"]], on="user_id")
ap = ap[(ap["day"] < ap["ref_day"]) & (ap["day"] >= ap["ref_day"] - pd.Timedelta(days=APP_LOOKBACK_DAYS))]
ap["family"] = ap["event"].map({e: family_of(e) for e in ap["event"].unique()})
n_grp = B["group"].value_counts()
has_moe = B["user_id"].isin(app["user_id"].unique())
print(f"part B app: customers with any app event since {app_from}: {B[has_moe].groupby('group').size().to_dict()} of {n_grp.to_dict()}")

# activity level: days active in the app, and share with no app activity at all in the look-back
act_days = ap.groupby("user_id")["day"].nunique().reindex(B["user_id"]).fillna(0)
ACT = (B.assign(app_days=act_days.to_numpy()).groupby("group")["app_days"]
       .agg(no_app_activity=lambda s: round((s == 0).mean() * 100, 1), median_app_days="median", mean_app_days="mean").round(1))
print(f"\napp activity in the {APP_LOOKBACK_DAYS} days before the reference day:"); print(ACT.to_string())

share = lambda col: (ap.groupby([col, "group"])["user_id"].nunique().unstack(fill_value=0) / n_grp * 100).round(1)
FAM = share("family").reindex(columns=["long-stayer", "long-tenure leaver"])
FAM["stayer vs leaver (x)"] = (FAM["long-stayer"] / FAM["long-tenure leaver"]).round(2)
print(f"\n% of customers using each app family in the {APP_LOOKBACK_DAYS} days before the reference day:")
print(FAM.sort_values("stayer vs leaver (x)", ascending=False).to_string())

# event screen: events used by at least 200 customers in either group
EVS = share("event").reindex(columns=["long-stayer", "long-tenure leaver"])
EVS = EVS[(EVS * n_grp.reindex(EVS.columns) / 100).max(axis=1) >= 200].copy()
EVS["family"] = EVS.index.map(family_of)
EVS["stayer vs leaver (x)"] = (EVS["long-stayer"] / EVS["long-tenure leaver"]).round(2)
EVS = EVS.sort_values("stayer vs leaver (x)", ascending=False)
print("\nevents most typical of LONG-STAYERS (higher share than leavers):"); print(EVS.head(20).to_string())
print("\nevents most typical of LEAVERS (excluding the circular return flow):")
print(EVS[~EVS["family"].str.contains("circular")].tail(20).iloc[::-1].to_string())
