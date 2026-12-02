# =============================================================================
#  PART B (app): what long-stayers do in the app vs long-tenure leavers, in the APP_LOOKBACK_DAYS before the reference day
#    source   : MoEngage events (data from 27-Jun-2026), counted inside Spark per customer, event and IST day
#    left out : messages we sent (Email Delivered, SMS Sent, Notification Received ...): they measure our campaigns, not the customer
#    families : events grouped by name (first matching rule wins; see APP_FAMILIES). 'return flow' and 'dues / payments' are
#               CIRCULAR for leavers: those pages are how a customer leaves and settles, so they show the decision, not a cause
#    shares   : % of customers with at least one event of the family / event in the look-back (reference day left out)
#    check    : the same table for days APP_EARLY before the reference day. In days 31-60 stayers and leavers look the same,
#               so the extra app use of leavers in the last 30 days is the decision period, not a trait of stayers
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


MOE_FIRST_FULL_DAY = pd.Timestamp("2026-07-01")      # MoEngage export starts 27-Jun-2026; first day counted in full here
app_from = d(MOE_FIRST_FULL_DAY - pd.Timedelta(days=1))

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
ap0 = app[~app["event"].isin(SYSTEM)].assign(day=lambda x: pd.to_datetime(x["day"])).merge(B[["user_id", "group", "ref_day"]], on="user_id")
ap0["off"] = (ap0["ref_day"] - ap0["day"]).dt.days                          # days before the reference day
ap0["family"] = ap0["event"].map({e: family_of(e) for e in ap0["event"].unique()})
has_moe = B["user_id"].isin(app["user_id"].unique())
print(f"part B app: customers with any app event since {app_from}: {B[has_moe].groupby('group').size().to_dict()} of "
      f"{B['group'].value_counts().to_dict()}")


def app_window(lo, hi):
    """App use on days lo..hi before the reference day, for customers whose window starts on or after MOE_FIRST_FULL_DAY."""
    b = B[B["ref_day"] - pd.Timedelta(days=hi) >= MOE_FIRST_FULL_DAY]
    a = ap0[ap0["off"].between(lo, hi) & ap0["user_id"].isin(b["user_id"])]
    n = b["group"].value_counts()
    days = a.groupby("user_id")["day"].nunique().reindex(b["user_id"]).fillna(0)
    act = (b.assign(app_days=days.to_numpy()).groupby("group")["app_days"]
           .agg(customers="size", no_app_activity=lambda s: round((s == 0).mean() * 100, 1), median_app_days="median",
                mean_app_days="mean").round(1))
    share = lambda col: (a.groupby([col, "group"])["user_id"].nunique().unstack(fill_value=0) / n * 100).round(1)
    fam = share("family").reindex(columns=["long-stayer", "long-tenure leaver"])
    fam["stayer vs leaver (x)"] = (fam["long-stayer"] / fam["long-tenure leaver"]).round(2)
    return a, n, act, fam, share


LATE, EARLY = (1, APP_LOOKBACK_DAYS), APP_EARLY
ap, n_grp, ACT, FAM, share = app_window(*LATE)
_, _, ACT_EARLY, FAM_EARLY, _ = app_window(*EARLY)
print(f"\napp activity, days {LATE[0]}-{LATE[1]} before the reference day (the decision period for leavers):"); print(ACT.to_string())
print(f"\nCHECK: the same {EARLY[1] - EARLY[0] + 1} days a month EARLIER (days {EARLY[0]}-{EARLY[1]} before; reference days from "
      f"{MOE_FIRST_FULL_DAY + pd.Timedelta(days=EARLY[1]):%d-%b}):"); print(ACT_EARLY.to_string())

print(f"\n% of customers using each app family: days {LATE[0]}-{LATE[1]} before vs days {EARLY[0]}-{EARLY[1]} before")
print(pd.concat({f"days {LATE[0]}-{LATE[1]}": FAM, f"days {EARLY[0]}-{EARLY[1]}": FAM_EARLY}, axis=1)
      .sort_values((f"days {LATE[0]}-{LATE[1]}", "stayer vs leaver (x)"), ascending=False).to_string())

# event screen (days 1-30): events used by at least 200 customers in either group
EVS = share("event").reindex(columns=["long-stayer", "long-tenure leaver"])
EVS = EVS[(EVS * n_grp.reindex(EVS.columns) / 100).max(axis=1) >= 200].copy()
EVS["family"] = EVS.index.map(family_of)
EVS["stayer vs leaver (x)"] = (EVS["long-stayer"] / EVS["long-tenure leaver"]).round(2)
EVS = EVS.sort_values("stayer vs leaver (x)", ascending=False)
print(f"\nevents most typical of LONG-STAYERS, days {LATE[0]}-{LATE[1]} (higher share than leavers):"); print(EVS.head(20).to_string())
print(f"\nevents most typical of LEAVERS, days {LATE[0]}-{LATE[1]} (excluding the circular return flow):")
print(EVS[~EVS["family"].str.contains("circular")].tail(20).iloc[::-1].to_string())
