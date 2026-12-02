# Databricks notebook source
# MAGIC %md
# MAGIC # july_event_screen: every MoEngage event, July-2026 churners vs stayers
# MAGIC **Question:** of all the app events (MoEngage, data from 27-Jun-2026), which ones do July-2026 joiners who leave do differently from those who stay?
# MAGIC
# MAGIC **Groups** (July-2026 joiners with a MoEngage id; same joining rule and churn label as `churn_15d_model`)
# MAGIC | Group | Rule | Customers (data to 01-Dec-2026) |
# MAGIC |---|---|---|
# MAGIC | **churner** | placed the request behind their first FULL pickup (median 86 days after joining) | **4,541** |
# MAGIC | **stayer** | never placed a return request, still holds items, paid within 30 days | **10,730** |
# MAGIC | left out | partial returners, requests not yet picked up, cancelled requests only, stopped paying | 2,728 |
# MAGIC
# MAGIC **Same days for both groups:**
# MAGIC - A churner's events count from day 0 to the day before their request.
# MAGIC - Each stayer gets a cut-off drawn from the churners' request days, so both groups have the same window lengths (median 86 days).
# MAGIC - The **early view** drops the last 14 days of every window. It shows whether a difference exists before the decision period.
# MAGIC
# MAGIC **What is screened:** every event (310 occur inside the windows, out of 345 in the data), including messages we sent. For each event:
# MAGIC - % of churners and stayers who did it, and lift;
# MAGIC - churn rate among those who did it (base 29.7%);
# MAGIC - times and days per customer, and first day after joining;
# MAGIC - days before the request (churners);
# MAGIC - a significance test corrected for testing all events (q < 0.05).
# MAGIC
# MAGIC The full list is saved as `july_event_screen.csv` next to this notebook.
# MAGIC
# MAGIC ## Key findings (first run, data to 01-Dec-2026)
# MAGIC **Counts:**
# MAGIC - 93 events lean towards churners; 24 of these appear only in the last 14 days.
# MAGIC - 42 lean towards stayers, 98 show no difference and 77 are too rare to judge.
# MAGIC - Churners are slightly **more** active overall: 4.6 vs 4.1 action days per 30 days, 36 vs 29 distinct actions.
# MAGIC
# MAGIC | What | Event (churners vs stayers, % who did it) | When (churners, median days before the request) |
# MAGIC |---|---|---|
# MAGIC | **Disputes and queries** | Dispute enrichment proceed **5.3 vs 0.5**; dispute selection page 4.1 vs 0.3; raise query 1.9 vs 0.2 | ~22-24 days before |
# MAGIC | **FAQ page** | **9.1 vs 0.8** (12x; 6.6x in the early view) | ~14 days before |
# MAGIC | **Looking at buying instead (TTO)** | TTO product selection **5.6 vs 0.5**; TTO offers 1.6 vs 0.2 | ~19-22 days before |
# MAGIC | **Renewal offers and coupons** | renewal offers applied 1.6 vs 0.3; coupon info 0.8 vs 0.1 | ~20-24 days before |
# MAGIC | **Splitting a bundle** | bundle break sheet 3.9 vs 1.3; confirmed 2.2 vs 0.7 | ~19-25 days before |
# MAGIC | **Switching autopay off (ACM flow)** | cancel-autopay clicked **10.1 vs 5.0** | ~28 days before |
# MAGIC | **Refunds pages** | refunds list 24.3 vs 13.6 | ~47 days before |
# MAGIC | **Return flow (circular: this is how they leave)** | return screen opened 69.6 vs 17.1; retention pitch 41.8 vs 3.2; dues page 26.5 vs 2.8 | screen first opened ~26 days before |
# MAGIC | **Stayers: commit and add** | Order Placed in app **6.4 vs 2.7**; bulk tenure change **42.5 vs 32.0**; renewal tenure selected 46.6 vs 37.3; min-tenure check 14.4 vs 10.4; autopay pitch accepted 32.9 vs 27.4; plan merge (CTD) 4.7 vs 2.7; care add-on pages; UNLMTD browsing | |
# MAGIC | **Messages we sent** | the same reach: email 94 vs 94, SMS 92 vs 91; Android push clicked 13.5 vs 10.9 | |
# MAGIC
# MAGIC **In one line:** leavers show their hand 2-4 weeks before the request. They open the return screen, raise disputes and queries, read the FAQ, price a buy-out or bundle break, look for renewal discounts and switch autopay off. Stayers commit: they extend tenure, accept autopay, merge plans and order more.
# MAGIC
# MAGIC **Caveats**
# MAGIC - **Plan / order cancellation events** ("Cancelled Products Selected", 2.2 vs 0.04) are likely part of leaving for churners: they come late, while stayers use them in week 1 to cancel an order before delivery.
# MAGIC - **Address selection** (55.5 vs 34.8) is used both at checkout (stayers: day 4) and for the pickup address (churners: day 25).
# MAGIC - **Events are compared by name only.** Event attributes (which FAQ, which dispute reason, which items) are not used yet.
# MAGIC - **Requests placed in the last ~2 weeks** without a pickup yet are left out of both groups.

# COMMAND ----------

# =============================================================================
#  1. SETTINGS: the only cell you normally edit
# =============================================================================
JOIN_FROM, JOIN_TO = "2026-07-01", "2026-07-31"     # July-2026 joiners (MoEngage data starts 27-Jun-2026, so day 0 is covered)
PAID_GRACE_DAYS = 30            # stayer = still paying: items paid up to at most 30 days before the data date
TEST_ACCOUNTS = [1243606]       # internal test account (goes through the return flow for QA), left out
LATE_DAYS = 14                  # 'early' view leaves out the last 14 days before the request (and the same for stayers)
MIN_DOERS = 30                  # an event done by fewer customers than this (both groups together) is marked 'too rare'
SEED = 7                        # random draw of the stayers' matched cut-off days
CSV_PATH = "/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/july_event_screen.csv"

print(f"July joiners {JOIN_FROM}..{JOIN_TO} | churner = request behind the first FULL pickup | stayer = never requested a return, "
      f"holds items, paid within {PAID_GRACE_DAYS} days | early view drops the last {LATE_DAYS} days")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Groups and matched windows

# COMMAND ----------

# =============================================================================
#  GROUPS: July joiners split into churners and stayers (same rules as churn_15d_model and long_stayer_activities)
#    joined   = first rental item (not cancelled) delivered or activated in July 2026 (day 0)
#    churner  = placed the return request behind their first FULL pickup (any day up to the data date); decision day = IST
#               day of that request. Requests placed on day 0 are left out (no days before them to look at)
#    stayer   = never placed a rental return request (cancelled ones count), still holds a rental item today
#               (ACTIVE / RENEWAL_OVERDUE / AWAITING_RENEWAL_PAYMENT) and those items are paid up to at most PAID_GRACE_DAYS ago
#    other    = everyone else (partial returners, requests not yet picked up, cancelled requests only, stopped paying): left out
#    only customers with a MoEngage id are compared (events need one)
# =============================================================================
import numpy as np
import pandas as pd
from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")   # toPandas() returns UTC timestamps
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)
IST = pd.Timedelta(minutes=330)
SMS = "furlenco_silver.order_management_systems_evolve"
ITEMS, RETURNS = f"{SMS}.items", f"{SMS}.returns"
CHURN = "furlenco_gold.analytics.rental_churn_query"
MOE_EVENTS, MOE_USERS = "furlenco_silver.moengage.moengage_events", "furlenco_silver.moengage.moengage_users"
HELD = ["ACTIVE", "RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"]
d = lambda x: pd.Timestamp(x).date().isoformat()


def ts(s):
    """Spark TIMESTAMP (UTC) -> naive pandas UTC datetime."""
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if s.dt.tz is not None else s


ist_day = lambda s: (ts(s) + IST).dt.normalize()

# ---- spark reads ----
refreshed = spark.table(CHURN).select(F.max("refreshed_at")).toPandas().iloc[0, 0]
rental = (F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") != "CANCELLED")
cohort_sdf = (spark.table(ITEMS).filter(rental).groupBy("user_id")
              .agg(F.least(F.min("delivery_date"), F.min("activation_date")).alias("acquired"))
              .filter((F.col("acquired") >= JOIN_FROM) & (F.col("acquired") <= JOIN_TO)))
in_cohort = lambda sdf: sdf.join(cohort_sdf.select("user_id"), "user_id", "left_semi")
cohort = cohort_sdf.toPandas()
items_now = (in_cohort(spark.table(ITEMS).filter(F.col("vertical") == "FURLENCO_RENTAL"))
             .select("user_id", F.col("id").alias("item_id"), "state", "charged_till_date").toPandas())
requests = in_cohort(spark.table(RETURNS).filter(F.col("vertical") == "FURLENCO_RENTAL")
                     .select(F.try_variant_get("user_details_id", "$", "bigint").alias("user_id"), F.col("id").alias("return_id"),
                             "state", "created_at")).toPandas()
cohort_item_ids = (in_cohort(spark.table(ITEMS).filter(rental)).select(F.col("id").alias("item_ids"), F.col("user_id").alias("cohort_user_id")))
full_req = (spark.table(CHURN)
            .filter((F.col("rnk") == 1) & (F.col("Transaction_type") == "return_item") & (F.col("churn_flag") == "FULL")
                    & (F.col("pickup_date") >= JOIN_FROM))
            .join(cohort_item_ids, "item_ids")
            .join(spark.table(RETURNS).select(F.col("id").alias("transaction_id"), F.col("created_at").alias("requested_at")), "transaction_id")
            .select(F.col("cohort_user_id").alias("user_id"), "pickup_date", "requested_at").toPandas())
moe_users_sdf = in_cohort(spark.table(MOE_USERS).select("moengage_user_id", "user_id"))
moe_users = moe_users_sdf.toPandas()

# ---- pandas from here ----
refreshed = pd.Timestamp(refreshed)
refreshed = refreshed.tz_convert(None) if refreshed.tz is not None else refreshed
DATA_END = refreshed.normalize() - pd.Timedelta(days=1)                       # last full day of data
k = cohort.assign(acquired=pd.to_datetime(cohort["acquired"]))
k = k[~k["user_id"].isin(TEST_ACCOUNTS)].reset_index(drop=True)
acq = k.set_index("user_id")["acquired"]

n_req = requests[requests["user_id"].isin(acq.index)].groupby("user_id").size()
held = items_now[items_now["state"].isin(HELD)].assign(charged_till_date=lambda x: pd.to_datetime(x["charged_till_date"]))
paid_till = held.groupby("user_id")["charged_till_date"].max()

fr = full_req.assign(pickup_date=ts(full_req["pickup_date"]).dt.normalize(), decision_day=ist_day(full_req["requested_at"]))
fr = fr.merge(k[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first_churn = fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort").drop_duplicates("user_id").set_index("user_id")

k["n_requests"] = k["user_id"].map(n_req).fillna(0).astype(int)
k["paid_till"] = k["user_id"].map(paid_till)
k["decision_day_n"] = (k["user_id"].map(first_churn["decision_day"]) - k["acquired"]).dt.days
k["tenure_days"] = (DATA_END - k["acquired"]).dt.days
k["has_moengage_id"] = k["user_id"].isin(set(moe_users["user_id"]))
paying = k["paid_till"] >= DATA_END - pd.Timedelta(days=PAID_GRACE_DAYS)
k["group"] = np.select([k["decision_day_n"] >= 1,
                        (k["n_requests"] == 0) & k["paid_till"].notna() & paying],
                       ["churner", "stayer"], "other")
k.loc[k["decision_day_n"] == 0, "group"] = "other"                          # request on the joining day: nothing before it

print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} July joiners")
print(k.groupby("group").agg(customers=("user_id", "size"), with_moengage_id=("has_moengage_id", "sum"),
                             median_decision_day=("decision_day_n", "median"), median_tenure=("tenure_days", "median")).to_string())
K = k[k["group"].isin(["churner", "stayer"]) & k["has_moengage_id"]].copy()
print(f"\ncompared (with a MoEngage id): {K['group'].value_counts().to_dict()}; churn share {(K['group'] == 'churner').mean():.1%}")
print("churners by decision day (days after joining):",
      K.loc[K["group"] == "churner", "decision_day_n"].describe(percentiles=[.1, .25, .5, .75, .9]).round(0).to_dict())

# COMMAND ----------

# =============================================================================
#  MATCHED WINDOWS: the same days after joining for churners and stayers (run the groups cell first)
#    churner : days 0 .. decision day - 1 (everything they did before placing the request)
#    stayer  : days 0 .. cut-off - 1, where the cut-off is drawn at random from the churners' decision days (and never later
#              than the stayer's own tenure), so both groups are looked at over the same spread of days after joining
#    early   : the same windows without their last LATE_DAYS days (only customers with at least 1 day left). Shows whether a
#              difference was there before the decision period or appears only in the final weeks before the request
# =============================================================================
rng = np.random.default_rng(SEED)
churn_days = K.loc[K["group"] == "churner", "decision_day_n"].to_numpy()
K["end_n"] = K["decision_day_n"]
st = K["group"] == "stayer"
K.loc[st, "end_n"] = np.minimum(rng.choice(churn_days, size=st.sum()), K.loc[st, "tenure_days"] + 1)
K["end_n"] = K["end_n"].astype(int)
K["early_end_n"] = K["end_n"] - LATE_DAYS
N = K["group"].value_counts()
N_EARLY = K[K["early_end_n"] >= 1]["group"].value_counts()
print("window length (days) by group:")
print(K.groupby("group")["end_n"].describe(percentiles=[.1, .5, .9]).round(0).to_string())
print(f"\nearly view (window minus the last {LATE_DAYS} days, at least 1 day left): {N_EARLY.to_dict()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Events and the screen
# MAGIC Every event, churners vs stayers. The full table is saved as CSV and shown for download; the printed lists below are the top churner-leaning (not circular), early churner-leaning, stayer-leaning, and messages.

# COMMAND ----------

# =============================================================================
#  EVENTS: every MoEngage event of these customers, counted inside Spark per customer, event and IST day (nothing left out:
#  messages we sent are kept and marked in the next cell). Only the daily counts come into pandas
#    then, per customer and event, inside the matched window: did it (yes / no), times, days, first day after joining;
#    and whether they did it in the early window
# =============================================================================
MOE_FROM = "2026-06-30"
# ---- spark reads ----
events = (spark.table(MOE_EVENTS).select("moengage_user_id", "event", "event_timestamp", "export_day")
          .filter((F.col("export_day") >= d(pd.Timestamp(MOE_FROM) - pd.Timedelta(days=1)))
                  & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))) & (F.col("event_timestamp") >= MOE_FROM))
          .join(moe_users_sdf, "moengage_user_id")
          .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
          .groupBy("user_id", "event", "day").agg(F.count("*").alias("n")).toPandas())

# ---- pandas from here ----
ev = events[events["user_id"].isin(K["user_id"])].assign(day=lambda x: pd.to_datetime(x["day"]))
ev = ev.merge(K[["user_id", "group", "acquired", "end_n", "early_end_n"]], on="user_id")
ev["day_n"] = (ev["day"] - ev["acquired"]).dt.days
ev = ev[(ev["day_n"] >= 0) & (ev["day_n"] < ev["end_n"])]
ev["early"] = ev["day_n"] < ev["early_end_n"]
UE = (ev.groupby(["user_id", "group", "event"], as_index=False)
      .agg(times=("n", "sum"), days=("day", "nunique"), first_day=("day_n", "min"), early=("early", "max")))
print(f"{len(ev):,} customer-event-days inside the windows; {UE['event'].nunique()} distinct events; "
      f"{UE['user_id'].nunique():,} of {len(K):,} customers have at least one event")

# COMMAND ----------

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

# COMMAND ----------

# =============================================================================
#  OVERALL AND BY FAMILY (run the event screen first)
#    overall   per customer inside the matched window: days with any customer action, distinct actions, messages received;
#              share with no customer action at all
#    families  % of each group who did at least one event of the family (full window and early view)
# =============================================================================
act = UE[UE["event"].map(S["kind"]) == "customer action"]
msg = UE[UE["event"].map(S["kind"]) == "message we sent"]
per = pd.DataFrame({"action_days": ev[ev["event"].map(S["kind"]) == "customer action"].groupby("user_id")["day"].nunique(),
                    "distinct_actions": act.groupby("user_id")["event"].nunique(),
                    "messages_received": msg.groupby("user_id")["times"].sum()}).reindex(K["user_id"]).fillna(0)
per["group"], per["window_days"] = K["group"].to_numpy(), K["end_n"].to_numpy()
per["action_days_per_30"] = per["action_days"] / per["window_days"].clip(lower=1) * 30
OVERALL = per.groupby("group").agg(customers=("group", "size"), no_action_pct=("action_days", lambda s: round((s == 0).mean() * 100, 1)),
                                   median_window_days=("window_days", "median"), median_action_days=("action_days", "median"),
                                   action_days_per_30_days=("action_days_per_30", "mean"), median_distinct_actions=("distinct_actions", "median"),
                                   mean_messages_received=("messages_received", "mean")).round(1)
print("overall activity inside the matched windows:")
print(OVERALL.to_string())

fam_users = UE.assign(family=UE["event"].map(S["family"]))
fam = fam_users.groupby(["family", "group"])["user_id"].nunique().unstack(fill_value=0)
fam_e = fam_users[fam_users["early"]].groupby(["family", "group"])["user_id"].nunique().unstack(fill_value=0).reindex(fam.index, fill_value=0)
FAMS = pd.DataFrame({"events_in_family": S.groupby("family").size(),
                     "churner_%": fam["churner"] / nC * 100, "stayer_%": fam["stayer"] / nS * 100,
                     "early_churner_%": fam_e["churner"] / max(nCe, 1) * 100, "early_stayer_%": fam_e["stayer"] / max(nSe, 1) * 100})
FAMS["lift"] = FAMS["churner_%"] / FAMS["stayer_%"]
FAMS["early_lift"] = FAMS["early_churner_%"] / FAMS["early_stayer_%"]
FAMS = FAMS.round(2).sort_values("lift", ascending=False)
print("\n% of customers using each family (full window and early view):")
print(FAMS.to_string())

# COMMAND ----------

# =============================================================================
#  FULL LIST: saved as CSV next to this notebook (open it from the workspace, or download the table below), then the top
#  events of each kind. Columns are explained in the event-screen cell
# =============================================================================
COLS = ["kind", "family", "signal", "circular", "churners_did", "stayers_did", "churner_%", "stayer_%", "diff_pp", "lift",
        "churn_if_done_%", "early_churner_%", "early_stayer_%", "early_lift", "times_churner", "times_stayer", "days_churner",
        "days_stayer", "first_day_churner", "first_day_stayer", "days_before_request_churner", "p", "q", "early_q"]
OUT = SCREEN[COLS].rename_axis("event").reset_index()
try:
    OUT.to_csv(CSV_PATH, index=False)
    print(f"saved {len(OUT)} events to {CSV_PATH}")
except Exception as e:                                       # workspace files not writable here: use the table's download
    print(f"could not save the CSV ({type(e).__name__}); download it from the table below")
display(OUT)

show = ["family", "churner_%", "stayer_%", "diff_pp", "lift", "churn_if_done_%", "early_lift", "first_day_churner", "first_day_stayer",
        "days_before_request_churner", "signal"]
ok = (S["kind"] == "customer action") & (S["signal"] != "too rare")
print(f"\nCHURNER-LEANING customer actions, NOT circular, by lift (base churn share {base:.1f}%):")
print(S[ok & ~S["circular"] & S["signal"].str.startswith("churner")].sort_values("lift", ascending=False)[show].head(40).to_string())
print("\nCHURNER-LEANING already in the EARLY view (before the last 14 days), not circular, by early lift:")
print(S[ok & ~S["circular"] & (S["signal"] == "churner-leaning")].sort_values("early_lift", ascending=False)[show].head(30).to_string())
print("\nSTAYER-LEANING customer actions, by lift (lowest first):")
print(S[ok & (S["signal"] == "stayer-leaning")].sort_values("lift")[show].head(40).to_string())
print("\nMESSAGES and RESPONSES:")
print(S[S["kind"] != "customer action"][show].to_string())

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Charts

# COMMAND ----------

# =============================================================================
#  CHARTS (run the event screen first)
#    1. the 25 customer actions most typical of churners (not circular, q < 0.05), by lift
#    2. the 25 customer actions most typical of stayers (q < 0.05), by lift
#    3. families: lift over the full window and in the early view (1 = no difference; log scale)
# =============================================================================
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#9aa0a6"


def pair_bars(ax, df, title):
    y = np.arange(len(df))
    ax.barh(y + 0.2, df["churner_%"], height=0.4, color=ORANGE, label=f"churners (n={nC:,})")
    ax.barh(y - 0.2, df["stayer_%"], height=0.4, color=BLUE, label=f"stayers (n={nS:,})")
    ax.set_yticks(y, [f"{e[:48]}  ({l:.1f}x)" for e, l in zip(df.index, df["lift"])], fontsize=8)
    ax.set_xlabel("% of customers who did it at least once (matched window)")
    ax.set_title(title, fontsize=10, loc="left")
    ax.legend(fontsize=8, loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)


ok = (S["kind"] == "customer action") & (S["signal"] != "too rare")
top_c = S[ok & ~S["circular"] & S["signal"].str.startswith("churner")].sort_values("lift", ascending=False).head(25).iloc[::-1]
top_s = S[ok & (S["signal"] == "stayer-leaning")].sort_values("lift").head(25).iloc[::-1]
fig, axes = plt.subplots(1, 3, figsize=(26, 10), gridspec_kw={"width_ratios": [1.2, 1.2, 1]})
pair_bars(axes[0], top_c, "1. Most typical of CHURNERS (not circular), lift in brackets")
pair_bars(axes[1], top_s, "2. Most typical of STAYERS, lift in brackets")
f = FAMS.sort_values("lift")
y = np.arange(len(f))
axes[2].barh(y + 0.2, f["lift"], height=0.4, color=ORANGE, label="full window")
axes[2].barh(y - 0.2, f["early_lift"], height=0.4, color=GREY, label=f"early view (without last {LATE_DAYS} days)")
axes[2].axvline(1, color="black", lw=0.8)
axes[2].set_xscale("log")
axes[2].set_yticks(y, f.index, fontsize=8)
axes[2].set_xlabel("lift: churner % / stayer % (log scale)")
axes[2].set_title("3. Families: churner vs stayer lift", fontsize=10, loc="left")
axes[2].legend(fontsize=8, loc="lower right", frameon=False)
axes[2].spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
