# Databricks notebook source
# MAGIC %md
# MAGIC # long_stayer_activities: what do customers who stay 1+ year without ever returning anything do?
# MAGIC **Question:** customers who joined in 2024-2025, have **never placed a return request** and are **still renting and paying a year or more later**: what do they do, and how does it differ from customers who leave?
# MAGIC
# MAGIC **Groups** (joined = first rental item delivered or activated, Jan-2024 to Nov-2025; same joining rule and churn label as `churn_15d_model`)
# MAGIC | Group | Rule | Customers (data to 01-Dec-2026) |
# MAGIC |---|---|---|
# MAGIC | **long-stayer** | never placed a rental return request (cancelled ones count), still holds items, paid up to at most 30 days ago | **22,808** (10% of joiners) |
# MAGIC | year-1 churner | placed the request behind their first FULL pickup within 365 days of joining | 130,417 (60%) |
# MAGIC | long-tenure leaver | placed that request Aug-Nov 2026, 365+ days after joining, as their first return request ever | 4,683 |
# MAGIC | never returned, not paying (side group) | never requested a return, still holds items, unpaid for 31+ days (87% for 180+ days: abandoned, not loyal) | 6,495 |
# MAGIC | cancelled requests only (side group) | every return request was cancelled, still holds items | 3,028 |
# MAGIC
# MAGIC **Two comparisons**
# MAGIC * **Part A, first year:** long-stayers vs year-1 churners in the same 60-day windows after joining. A churner counts in a window only if they were still with us for the whole window (left later that year), so both groups had the same time to act.
# MAGIC * **Part B, recent (Aug-Nov 2026, when app data exists):** long-stayers vs long-tenure leavers, in the 90 days (orders, payments, tickets, NPS) and 30 days (app) before the leaver's request. Stayers get a reference day spread over the same weeks.
# MAGIC
# MAGIC ## Key findings (first run, data to 01-Dec-2026; checked for the traps listed under each)
# MAGIC | Finding | First year: stayer vs churner, % per 60-day window | Recent: stayer vs leaver, 90 days before |
# MAGIC |---|---|---|
# MAGIC | **They have fewer problems and contact us half as often** | tickets **6.3 vs 12.1** (0.52x); delivery tickets 1.9 vs 4.2; repair tickets 1.7 vs 3.3; replacements 1.2 vs 1.9; service requests 3.3 vs 4.7 | tickets **6.3 vs 12.8**; billing tickets 3.8 vs 6.4 |
# MAGIC | **They pay late less often** (but most still miss a due date sometimes: 69% in the last 12 months) | overdue 30.3 vs 34.3; late fee **7.3 vs 11.1** (0.65x) | overdue 42.1 vs 55.2; late fee **13.1 vs 22.1** |
# MAGIC | **Autopay ON is not a marker; switching it OFF is a leaving sign** | on 37.5 vs 34.3; off 2.2 vs 3.3 | on 42.1 vs 42.2; off **3.9 vs 8.9** |
# MAGIC | **They commit longer, but mostly by construction.** A 6- or 12-month prepay makes leaving soon almost impossible; the 3-month prepay, which does not, is only a little higher | 3 months **8.8 vs 7.7** (1.15x); 6 months 5.5 vs 1.8; 12 months 0.8 vs 0.1 | 3 months 18.3 vs 10.8; 6 months 9.8 vs 0.6 (a leaver will not prepay) |
# MAGIC | **App use is the same until a leaver decides** | n/a (no app data before Jun-2026) | days 31-60 before: no app use **32.3% vs 29.7%**, median 1 vs 1 app day; days 1-30 before: 32.3% vs 13.7%, help / chatbot 8.7 vs 28.3%, service requests 5.2 vs 14.8%, swap 4.3 vs 10.3% |
# MAGIC | **NPS does not separate them** | n/a (NPS from 2026) | promoters 53.9 vs 55.0% of answers; mean score 7.3 vs 7.0 |
# MAGIC | **Upsells: no stayer habit** | 2.6 vs 5.2 (churners order more) | 2.5 vs 0.7 |
# MAGIC
# MAGIC **In one line:** long-stayers are low-friction renters. They have fewer product and delivery problems, contact us half as often and pay late less often. App use and NPS look the same as leavers' until the month a leaver decides. The 6-12 month prepays look like loyalty but mostly lock customers in; they are not evidence that prepaying makes people stay.
# MAGIC
# MAGIC **What long-stayers do (last 12 months, % of long-stayers):** paid by hand 94 | renewed on autopay 42 (autopay on today: 40) | missed a due date 69 | late fee 26 | paid ahead 3 months 32, 6 months 28, 12 months 12 | ticket 19 (billing 12) | service request 12 | ordered more 10 | buy-out 1.
# MAGIC
# MAGIC **Robustness checks built in:** churners count in a window only if they stayed 30+ days after it (`CHURNER_GAP_DAYS`), so their last weeks are left out. Ticket and late-fee gaps hardly move with the gap: 0.50 -> 0.52x and 0.61 -> 0.65x. Prepay is split by length, and app use is also shown a month earlier (`APP_EARLY`). Reweighting churners to long-stayers' joining months changes nothing material, except autopay on (churners 39.6% vs 37.5%).
# MAGIC
# MAGIC **Early signal worth testing in churn_15d:** a month before leaving, leavers already open the return flow more (9.4% vs 5.2%). Everything else in the app is flat until the final 30 days.
# MAGIC
# MAGIC **Caveats**
# MAGIC * **"Never returned anything" is strict.** Customers who add and return items (often heavy upsellers) are not long-stayers even if they stay; they sit in "other" (51,477). That partly explains the first-year upsell gap.
# MAGIC * **Payment rows are partly mechanical:** anyone who stays keeps renewing. Read them as *how* people pay. In Part B, "paid ahead" is also partly a consequence: someone about to leave will not prepay.
# MAGIC * **For leavers, the return flow and dues pages are circular** (they are how a customer leaves). The same likely holds for "Address Selection" / "Map" pages (pickup address).
# MAGIC * **Coverage:** swaps from Feb-2026, relocations from Sep-2026 (too few to compare), service requests from 29-Sep-2025, late fees from Oct-2025, tickets from Oct-2024 (customer-raised only, matched by phone or email), NPS and app events 2026 only.

# COMMAND ----------

# =============================================================================
#  1. SETTINGS: the only cell you normally edit
# =============================================================================
# cohort: customers whose first rental item was delivered or activated in these dates (same joining rule as churn_15d)
JOIN_FROM, JOIN_TO = "2024-01-01", "2025-11-30"     # JOIN_TO must be at least 365 days before the data date (checked below)
YEAR = 365                                          # long-stayers have held items at least this many days
PAID_GRACE_DAYS = 30                                # still paying = items paid up to at most 30 days before the data date
TEST_ACCOUNTS = [1243606]                           # internal test account (goes through the return flow for QA), left out

# Part A: first year after joining, in 60-day windows (days after joining, both ends included)
WINDOWS = [(0, 59), (60, 119), (120, 179), (180, 239), (240, 299)]
CHURNER_GAP_DAYS = 30             # a year-1 churner counts in a window only if they stayed this many days AFTER it (their last
                                  # weeks before leaving, with more tickets and late payments, are then never inside the window)

# Part B: recent behaviour (Aug-2026 on: app data exists from 27-Jun-2026, so a 30-day look-back fits)
RECENT_FROM = "2026-08-01"        # leavers: churning request on RECENT_FROM .. data date; stayers: a reference day in the same range
APP_LOOKBACK_DAYS = 30            # app events in the 30 days before the request / reference day
APP_EARLY = (31, 60)              # and, as a check, days 31-60 before it (a month before the decision period)
OPS_LOOKBACK_DAYS = 90            # orders, swaps, service requests, tickets, NPS in the 90 days before it

print(f"cohort {JOIN_FROM}..{JOIN_TO} | long-stayer = never placed a return request, still holds items, paid up to "
      f"{PAID_GRACE_DAYS} days before the data date | windows {WINDOWS} | recent part from {RECENT_FROM}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Groups
# MAGIC Who is a long-stayer and who they are compared with. The cell prints group sizes, tenure and items held.

# COMMAND ----------

# =============================================================================
#  GROUPS: who is a long-stayer, and who they are compared with
#    joined       = first rental item (not cancelled) delivered or activated between JOIN_FROM and JOIN_TO (day 0)
#    long-stayer  = never placed a rental return request (any state, cancelled ones included), still holds a rental item
#                   (ACTIVE / RENEWAL_OVERDUE / AWAITING_RENEWAL_PAYMENT) today, and those items are paid up to at most
#                   PAID_GRACE_DAYS before the data date. Everyone joined 365+ days ago, so all have stayed a year or more
#    side groups  = "never returned, not paying": never placed a request, holds items, unpaid for more than PAID_GRACE_DAYS
#                   (mostly 180+ days: abandoned / defaulted, not loyal); "cancelled requests only": every request was cancelled
#    year-1 churner = placed the return request behind their first FULL pickup within 365 days of joining (churn_15d's label
#                   with a 365-day window; decision day = IST day of that request)
#    long-tenure leaver (part B) = joined in the cohort, placed that request on RECENT_FROM or later, 365+ days after joining,
#                   and it was their first return request ever (so until then they looked exactly like a long-stayer)
# =============================================================================
import numpy as np
import pandas as pd
from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")   # toPandas() returns UTC timestamps
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)
IST = pd.Timedelta(minutes=330)
SMS = "furlenco_silver.order_management_systems_evolve"
ITEMS, RETURNS = f"{SMS}.items", f"{SMS}.returns"
CHURN = "furlenco_gold.analytics.rental_churn_query"
HELD = ["ACTIVE", "RENEWAL_OVERDUE", "AWAITING_RENEWAL_PAYMENT"]
d = lambda x: pd.Timestamp(x).date().isoformat()


def ts(s):
    """Spark TIMESTAMP (UTC) -> naive pandas UTC datetime."""
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if s.dt.tz is not None else s


ist_day = lambda s: (ts(s) + IST).dt.normalize()        # UTC timestamp -> IST calendar day

# ---- spark reads ----
refreshed = spark.table(CHURN).select(F.max("refreshed_at")).toPandas().iloc[0, 0]
rental = (F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") != "CANCELLED")
cohort_sdf = (spark.table(ITEMS).filter(rental).groupBy("user_id")
              .agg(F.least(F.min("delivery_date"), F.min("activation_date")).alias("acquired"))
              .filter((F.col("acquired") >= JOIN_FROM) & (F.col("acquired") <= JOIN_TO)))
in_cohort = lambda sdf, key="user_id": sdf.join(cohort_sdf.select(F.col("user_id").alias(key)), key, "left_semi")
cohort = cohort_sdf.toPandas()
items_now = (in_cohort(spark.table(ITEMS).filter(F.col("vertical") == "FURLENCO_RENTAL"))
             .select("user_id", F.col("id").alias("item_id"), "state", "charged_till_date").toPandas())
requests = (spark.table(RETURNS).filter(F.col("vertical") == "FURLENCO_RENTAL")
            .select(F.try_variant_get("user_details_id", "$", "bigint").alias("user_id"), F.col("id").alias("return_id"),
                    "state", "created_at"))
requests = in_cohort(requests).toPandas()
cohort_item_ids = (in_cohort(spark.table(ITEMS).filter(rental))
                   .select(F.col("id").alias("item_ids"), F.col("user_id").alias("cohort_user_id")))
full_req = (spark.table(CHURN)
            .filter((F.col("rnk") == 1) & (F.col("Transaction_type") == "return_item") & (F.col("churn_flag") == "FULL")
                    & (F.col("pickup_date") >= JOIN_FROM))
            .join(cohort_item_ids, "item_ids")
            .join(spark.table(RETURNS).select(F.col("id").alias("transaction_id"), F.col("created_at").alias("requested_at")),
                  "transaction_id")
            .select(F.col("cohort_user_id").alias("user_id"), "pickup_date", "requested_at").toPandas())
# ---- pandas from here ----
DATA_END = pd.Timestamp(refreshed).normalize() - pd.Timedelta(days=1)        # last full day of data
assert pd.Timestamp(JOIN_TO) <= DATA_END - pd.Timedelta(days=YEAR), "JOIN_TO must be at least YEAR days before the data date"

k = cohort.assign(acquired=pd.to_datetime(cohort["acquired"]))
k = k[~k["user_id"].isin(TEST_ACCOUNTS)].reset_index(drop=True)
acq = k.set_index("user_id")["acquired"]

# return requests: any state; first request ever, and whether all of them were cancelled
rq = requests[requests["user_id"].isin(acq.index)].assign(day=lambda x: ist_day(x["created_at"]))
rq_user = rq.groupby("user_id").agg(n_requests=("return_id", "size"), n_cancelled=("state", lambda s: (s == "CANCELLED").sum()),
                                    first_request_day=("day", "min"))

# items held today, and the date they are paid up to
held = items_now[items_now["state"].isin(HELD)].assign(charged_till_date=lambda x: pd.to_datetime(x["charged_till_date"]))
held_user = held.groupby("user_id").agg(items_held=("item_id", "size"), paid_till=("charged_till_date", "max"))

# churning request: the request behind the first FULL pickup on or after joining (same as churn_15d)
fr = full_req.assign(pickup_date=pd.to_datetime(full_req["pickup_date"]), decision_day=ist_day(full_req["requested_at"]))
fr = fr.merge(k[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first_churn = fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort").drop_duplicates("user_id").set_index("user_id")

k = k.join(rq_user, on="user_id").join(held_user, on="user_id")
k["n_requests"] = k["n_requests"].fillna(0).astype(int)
k["items_held"] = k["items_held"].fillna(0).astype(int)
k["decision_day"] = k["user_id"].map(first_churn["decision_day"])
k["decision_day_n"] = (k["decision_day"] - k["acquired"]).dt.days
k["tenure_days"] = (DATA_END - k["acquired"]).dt.days
paying = k["paid_till"] >= DATA_END - pd.Timedelta(days=PAID_GRACE_DAYS)
never_req, holds = k["n_requests"] == 0, k["items_held"] > 0
first_req_is_churn = k["first_request_day"] >= k["decision_day"]          # no return request before the churning one

GROUPS = ["long-stayer", "year-1 churner", "never returned, not paying", "cancelled requests only", "long-tenure leaver"]
k["group"] = np.select(
    [k["decision_day_n"].between(0, YEAR - 1),
     never_req & holds & paying,
     never_req & holds & ~paying,
     (k["n_requests"] > 0) & (k["n_requests"] == k["n_cancelled"]) & holds,
     (k["decision_day"] >= pd.Timestamp(RECENT_FROM)) & (k["decision_day_n"] >= YEAR) & first_req_is_churn],
    ["year-1 churner", "long-stayer", "never returned, not paying", "cancelled requests only", "long-tenure leaver"], "other")
LS = k[k["group"] == "long-stayer"]

summary = (k.groupby("group").agg(customers=("user_id", "size"), median_tenure_days=("tenure_days", "median"),
                                  median_items_held=("items_held", "median"), median_decision_day=("decision_day_n", "median"))
           .reindex(GROUPS + ["other"]))
summary["share_of_joiners"] = (summary["customers"] / len(k)).round(3)
print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} customers joined {JOIN_FROM} .. {JOIN_TO}")
print(summary.to_string())
print(f"\nlong-stayers by joining year: {LS['acquired'].dt.year.value_counts().sort_index().to_dict()}")
unpaid = (DATA_END - k.loc[k['group'] == 'never returned, not paying', 'paid_till']).dt.days
print(f"'never returned, not paying': median {unpaid.median():.0f} days unpaid; {(unpaid > 180).mean():.0%} unpaid for 180+ days")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Activities
# MAGIC Every dated customer action we can find (orders, renewals, payments, autopay, service, tickets, NPS), one row per customer, day and activity. Then a plain profile of long-stayers.

# COMMAND ----------

# =============================================================================
#  ACTIVITY READS: every customer action we can date, for the cohort, from 31-Dec-2023 (run the groups cell first)
#    each read keeps cohort customers only; big tables are counted inside Spark per customer and IST day, and only
#    those daily counts come into pandas. Times are converted to IST days (tickets carry a date only)
#    sources and the first date they hold data (an activity is only compared in windows that start after it):
#      upsell orders         SMS orders, is_upsell, not cancelled                                2024+
#      buy-outs              SMS rent_to_purchase_orders FULFILLED (terminate-to-own, rent-to-own)        2024+
#      renewals              SMS renewal_transactions DONE: AUTO_RENEWAL (autopay) or EXPLICIT_RENEWAL (paid by hand)   2024+
#      3+ month renewals     SMS renewals APPLIED with tenure_in_months >= 3 (paid ahead for 3/6/12 months)          2024+
#      went overdue          SMS state_transitions: an item moved to RENEWAL_OVERDUE (rent not paid on the due date)  2024+
#      autopay mandates      payments service (gringotts) autopay_mandates, rental                                   2024+
#      replacements          SMS replacements COMPLETED (product replaced)                                           2024+
#      tickets               Kapture tickets the customer raised (Outbound Calls and Junk left out), matched to the
#                            customer by phone (last 10 digits) or email inside Spark; tickets matching 2+ customers dropped  Nov-2024+
#      dues disputes         SMS disputes OUTSTANDING_DUES                                                           Jun-2025+
#      late-payment fees     SMS penalty LATE_PAYMENT_FEE, not cancelled                                              Oct-2025+
#      service requests      SMS product_concerns submitted (first UNDER_REVIEW; drafts never submitted left out)    29-Sep-2025+
#      swaps / upgrades      SMS swaps UPGRADE FULFILLED                                                             Feb-2026+
#      relocations           SMS relocation_cart_checkouts FULFILLED                                                 Sep-2026+
#      NPS answers           SurveySparrow furlenco_nps score (0-10), matched by FUR id                              2026
# =============================================================================
SINCE = "2023-12-31"
GRINGOTTS, GROOT = "furlenco_silver.gringotts_evolve", "furlenco_silver.groot"
USERS = "furlenco_silver.panem_evolve.users"
ist_date = lambda c: F.to_date(F.from_utc_timestamp(c, "Asia/Kolkata"))
uid_of = lambda c: F.try_variant_get(c, "$", "bigint")


def per_day(sdf, ts_col, *keys):
    """Count rows per customer, IST day (and keys) inside Spark; only the counts come into pandas."""
    return (in_cohort(sdf).withColumn("day", ist_date(ts_col)).groupBy("user_id", "day", *keys)
            .agg(F.count("*").alias("n")).toPandas())


T = lambda name: spark.table(f"{SMS}.{name}")
after = lambda c="created_at": F.col(c) >= SINCE

# ---- spark reads ----
raw = {}
raw["upsell"] = per_day(T("orders").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("is_upsell") == "true")
                                           & (F.col("state") != "CANCELLED") & after()), "created_at")
raw["buyout"] = per_day(T("rent_to_purchase_orders").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") == "FULFILLED") & after())
                        .withColumn("user_id", uid_of("user_details_id")), "created_at", "order_type")
rtx = T("renewal_transactions").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") == "DONE") & after())
raw["renewal"] = per_day(rtx, "created_at", "type")
raw["long_renewal"] = per_day(T("renewals").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") == "APPLIED")
                                                    & (F.col("tenure_in_months") >= 3) & after())
                              .join(rtx.select(F.col("id").alias("renewal_transaction_id"), "user_id"), "renewal_transaction_id"),
                              "created_at", "tenure_in_months")
raw["overdue"] = per_day(spark.table(f"{SMS}.state_transitions")
                         .filter((F.col("entity_type") == "ITEM") & (F.col("to_state") == "RENEWAL_OVERDUE") & after())
                         .select(F.col("entity_id").alias("item_id"), "created_at")
                         .join(T("items").filter(F.col("vertical") == "FURLENCO_RENTAL").select(F.col("id").alias("item_id"), "user_id"),
                               "item_id"), "created_at")
raw["replacement"] = per_day(T("replacements").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") == "COMPLETED") & after())
                             .withColumn("user_id", uid_of("user_details_id")), "created_at")
raw["dispute"] = per_day(T("disputes").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("category") == "OUTSTANDING_DUES") & after()),
                         "created_at")
raw["late_fee"] = per_day(T("penalty").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("type") == "LATE_PAYMENT_FEE")
                                              & (F.col("state") != "CANCELLED") & after()), "created_at")
submitted = (spark.table(f"{SMS}.state_transitions")
             .filter((F.col("entity_type") == "PRODUCT_CONCERN") & (F.col("to_state") == "UNDER_REVIEW") & after())
             .groupBy(F.col("entity_id").alias("concern_id")).agg(F.min("created_at").alias("submitted_at")))
raw["concern"] = per_day(T("product_concerns").filter(F.col("vertical") == "FURLENCO_RENTAL")
                         .select(F.col("id").alias("concern_id"), uid_of("user_details_id").alias("user_id"))
                         .join(submitted, "concern_id"), "submitted_at")
raw["swap"] = per_day(T("swaps").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("action") == "UPGRADE")
                                        & (F.col("state") == "FULFILLED") & after()), "created_at")
raw["relocation"] = per_day(T("relocation_cart_checkouts").filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") == "FULFILLED")
                                                                  & after()), "created_at")
mandates = (in_cohort(spark.table(f"{GRINGOTTS}.autopay_mandates").filter((F.col("vertical") == "FURLENCO_RENTAL") & after()))
            .select("user_id", F.col("id").alias("mandate_id"), "status", "deactivation_agent", "created_at", "status_updated_at",
                    "deactivated_at").toPandas())

# tickets: personal data (phone, email) is used for matching inside Spark only; pandas gets ticket id, customer id, date, codes
users_keys = in_cohort(spark.table(USERS).select(F.col("id").cast("bigint").alias("user_id"), "contact_no", "email_id", "identifier"))
phone10 = lambda c: F.substring(F.translate(F.col(c), "+-() ", ""), -10, 10)
tk = (spark.table(f"{GROOT}.kapture_tickets")
      .filter((F.col("createDate") >= "2024-10-01") & (F.col("ticketStatus") != "Junk") & (F.col("dispL1") != "Outbound Calls"))
      .select("ticketId", "createDate", "dispL1", "dispL3", phone10("customerPhone").alias("phone"),
              F.lower(F.trim("customerEmail")).alias("email")))
by_phone = tk.join(users_keys.select("user_id", phone10("contact_no").alias("phone")).filter(F.length("phone") == 10), "phone")
by_email = tk.join(users_keys.select("user_id", F.lower(F.trim("email_id")).alias("email")).filter(F.col("email").contains("@")), "email")
tk_users = (by_phone.select("ticketId", "user_id").unionByName(by_email.select("ticketId", "user_id")).distinct())
one_user = tk_users.groupBy("ticketId").agg(F.count("*").alias("n_users")).filter(F.col("n_users") == 1).select("ticketId")
tickets = (tk_users.join(one_user, "ticketId").join(tk.select("ticketId", "createDate", "dispL1", "dispL3").dropDuplicates(["ticketId"]),
                                                    "ticketId")
           .select("ticketId", "user_id", F.col("createDate").alias("day"), "dispL1", "dispL3").toPandas())
nps = (spark.table(f"{GROOT}.surveysparrow_answers")
       .filter((F.col("survey_name") == "furlenco_nps") & (F.col("question_code") == "score"))
       .select(F.upper("fur_id").alias("identifier"), "submission_id", F.col("answer_text").alias("score"), "created_at")
       .join(users_keys.select("user_id", "identifier"), "identifier")
       .select("user_id", "submission_id", "score", "created_at").toPandas())

# COMMAND ----------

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

# COMMAND ----------

# =============================================================================
#  LONG-STAYERS AT A GLANCE: what they do, with no comparison (run the activity-table cell first)
#    ever         = % of long-stayers who did it at least once since joining (or since the source starts, if later)
#    last 12 mon. = % who did it in the 365 days up to the data date (sources that start later than that are shown as n/a)
#    autopay on now = a rental autopay mandate still active today
# =============================================================================
ls_ids = LS["user_id"]
e_ls = EV[EV["user_id"].isin(ls_ids)]
recent_from = DATA_END - pd.Timedelta(days=YEAR - 1)
GLANCE = pd.DataFrame({
    "ever (%)": e_ls.groupby("activity")["user_id"].nunique() / len(ls_ids) * 100,
    "last 12 months (%)": e_ls[e_ls["day"] >= recent_from].groupby("activity")["user_id"].nunique() / len(ls_ids) * 100,
}).reindex(ACTIVITIES.index)
GLANCE.loc["had autopay on", "ever (%)"] = M[M["user_id"].isin(ls_ids)]["user_id"].nunique() / len(ls_ids) * 100
GLANCE.loc["had autopay on", "last 12 months (%)"] = np.nan
GLANCE.loc[ACTIVITIES["from"] > recent_from, "last 12 months (%)"] = np.nan
GLANCE = ACTIVITIES[["kind", "from"]].assign(**{"from": ACTIVITIES["from"].dt.strftime("%b-%Y")}).join(GLANCE.round(1))
print(f"{len(ls_ids):,} long-stayers; median {LS['tenure_days'].median():.0f} days with us, median {LS['items_held'].median():.0f} items held")
print(f"autopay on now: {M[M['user_id'].isin(ls_ids) & (M['status'] == 2)]['user_id'].nunique() / len(ls_ids):.0%} of long-stayers")
print(GLANCE.to_string())

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Part A: the first year, long-stayers vs year-1 churners
# MAGIC Same 60-day windows after joining. A year-1 churner counts in a window only if they stayed `CHURNER_GAP_DAYS` (30) days after it. The comparison is then "will leave later this year" vs "stays", and a churner's last weeks before leaving never fall inside the window. Shares are pooled over windows; the second table shows each window. Read `paid ahead: 6 / 12 months` as partly built in: a customer who prepays that long can hardly leave inside year 1.

# COMMAND ----------

# =============================================================================
#  PART A: FIRST YEAR. What long-stayers do vs year-1 churners, in the same 60-day windows after joining
#    a customer counts in a window only if they were with us for the WHOLE window:
#      long-stayers                 all (they stayed 365+ days)
#      year-1 churners              only those whose churning request came at least CHURNER_GAP_DAYS AFTER the window ended
#                                   (and before day 365), so both groups had the same time to act and a churner's last weeks
#                                   before leaving are never inside the window; the difference is "leaves later this year" vs "stays"
#    'paid ahead: 6 / 12 months' are partly built in: a customer who prepays 6-12 months can hardly leave inside year 1
#      side groups                  all
#    and only if the activity's source has data for the whole window (window start on or after the source's 'from' date)
#    share = customers who did the activity at least once in the window / customers counted in that window
#    pooled = all windows together (customer-window rows), i.e. "in a typical 60-day stretch of the first year"
# =============================================================================
A_GROUPS = ["long-stayer", "year-1 churner", "never returned, not paying", "cancelled requests only"]
base = k[k["group"].isin(A_GROUPS)][["user_id", "group", "acquired", "decision_day_n"]]
WLAB = [f"days {w0}-{w1}" for w0, w1 in WINDOWS]
rows = []
for (w0, w1), lab in zip(WINDOWS, WLAB):
    b = base[(base["group"] != "year-1 churner") | (base["decision_day_n"] > w1 + CHURNER_GAP_DAYS)].assign(window=lab, w0=w0, w1=w1)
    rows.append(b)
CW = pd.concat(rows, ignore_index=True)                                         # customer-window rows
CW["window"] = pd.Categorical(CW["window"], categories=WLAB, ordered=True)
CW["w_start"] = CW["acquired"] + pd.to_timedelta(CW["w0"], unit="D")


def window_of(day_n):
    """Window label for days after joining (NaN outside the windows)."""
    lab = pd.Series(np.nan, index=day_n.index, dtype=object)
    for (w0, w1), name in zip(WINDOWS, WLAB):
        lab[(day_n >= w0) & (day_n <= w1)] = name
    return lab


def window_flags(cw, ev, mand):
    """1 if the customer did the activity in the window, NaN if the source has no data for that window."""
    e = ev.assign(window=window_of(ev["day_n"])).dropna(subset=["window"])[["user_id", "window", "activity"]].drop_duplicates()
    e = e.assign(hit=1.0).pivot_table(index=["user_id", "window"], columns="activity", values="hit", aggfunc="max")
    keys = pd.MultiIndex.from_arrays([cw["user_id"], cw["window"].astype(str)])
    out = pd.DataFrame({a: (e[a].reindex(keys).to_numpy() if a in e else np.nan) for a in ACTIVITIES.index}, index=cw.index).fillna(0.0)
    m = mand.merge(cw[["user_id", "w0", "w1"]].reset_index(), on="user_id")
    on = m[(m["on_n"] <= m["w1"]) & (m["off_n"] >= m["w0"])].groupby("index").size()
    out["had autopay on"] = on.reindex(cw.index).fillna(0).gt(0).astype(float)
    for a in ACTIVITIES.index:
        out.loc[cw["w_start"] < ACTIVITIES.at[a, "from"], a] = np.nan
    return out


FL = window_flags(CW, EV, M)
CWF = pd.concat([CW, FL], axis=1)
share = CWF.groupby("group")[list(ACTIVITIES.index)].mean().T.reindex(columns=A_GROUPS)
n_rows = CWF.groupby("group")[list(ACTIVITIES.index)].count().T.reindex(columns=A_GROUPS)
PART_A = ACTIVITIES[["kind"]].join((share * 100).round(1))
PART_A["stayer vs churner (x)"] = (share["long-stayer"] / share["year-1 churner"]).round(2)
PART_A["churner rows"] = n_rows["year-1 churner"]
print("PART A: % of customers doing each activity in a 60-day window of their first year (pooled over windows)")
print(f"customer-window rows: {CW.groupby('group').size().reindex(A_GROUPS).to_dict()}")
print(PART_A.to_string())

# per window, long-stayers vs year-1 churners (the pooled numbers above could hide a trend over the year)
BY_WIN = (CWF[CWF["group"].isin(["long-stayer", "year-1 churner"])].groupby(["window", "group"], observed=True)[list(ACTIVITIES.index)].mean() * 100).round(1)
print("\nby window (%):")
print(BY_WIN.T.to_string())

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Part B: recent behaviour, long-stayers vs long-tenure leavers (both with us 365+ days)
# MAGIC SMS and payment activity in the 90 days before the leaver's request, and app use in the 30 days before it. Stayers get a reference day spread over the same weeks. App use is also shown for days 31-60 before, a month before the decision period, where the two groups look alike. Return-flow and dues pages are circular for leavers.

# COMMAND ----------

# =============================================================================
#  PART B: RECENT BEHAVIOUR. Long-stayers vs long-tenure leavers (both with us 365+ days), Aug-2026 onwards
#    leavers   : reference day = the day of their churning request (on RECENT_FROM .. data date, 365+ days after joining,
#                their first return request ever)
#    stayers   : reference day spread evenly over the same dates (RECENT_FROM + user_id mod number of days), so both groups
#                are looked at over the same calendar weeks
#    look-back : orders, swaps, service requests, tickets, payments, NPS in the OPS_LOOKBACK_DAYS before the reference day
#                (the reference day itself left out); an activity is shown only if its source covers the whole look-back
#    careful   : for leavers the look-back ends in the decision to leave; return-related tickets there are part of
#                leaving (circular), not a cause
# =============================================================================
n_days = (DATA_END - pd.Timestamp(RECENT_FROM)).days + 1
B = k[k["group"].isin(["long-stayer", "long-tenure leaver"])][["user_id", "group", "acquired", "decision_day"]].copy()
B["ref_day"] = np.where(B["group"] == "long-tenure leaver", B["decision_day"],
                        pd.Timestamp(RECENT_FROM) + pd.to_timedelta(B["user_id"] % n_days, unit="D"))
B["ref_day"] = pd.to_datetime(B["ref_day"])
B["ref_n"] = (B["ref_day"] - B["acquired"]).dt.days
print(f"part B: {B['group'].value_counts().to_dict()}; reference days by month:")
print(B.groupby(["group", B["ref_day"].dt.to_period("M")]).size().unstack(0).to_string())

look_from = B["ref_day"].min() - pd.Timedelta(days=OPS_LOOKBACK_DAYS)
e = EV.merge(B[["user_id", "ref_n"]], on="user_id")
e = e[(e["day_n"] < e["ref_n"]) & (e["day_n"] >= e["ref_n"] - OPS_LOOKBACK_DAYS)]
hit = e.groupby(["user_id", "activity"]).size().unstack(fill_value=0).gt(0).astype(float)
FB = hit.reindex(B["user_id"]).fillna(0.0).reindex(columns=ACTIVITIES.index, fill_value=0.0)
m = M.merge(B[["user_id", "ref_n"]], on="user_id")
FB["had autopay on"] = (m[(m["on_n"] < m["ref_n"]) & (m["off_n"] >= m["ref_n"] - OPS_LOOKBACK_DAYS)].groupby("user_id").size()
                        .reindex(B["user_id"]).fillna(0).gt(0).astype(float).to_numpy())
for a in ACTIVITIES.index:
    if ACTIVITIES.at[a, "from"] > look_from:
        FB[a] = np.nan
FB.index = B.index

# NPS: answered in the look-back, and the latest score given before the reference day
nx = nps.assign(day=ist_day(nps["created_at"]), score=pd.to_numeric(nps["score"], errors="coerce")).merge(B[["user_id", "ref_day"]], on="user_id")
nx = nx[(nx["day"] < nx["ref_day"]) & (nx["day"] >= nx["ref_day"] - pd.Timedelta(days=OPS_LOOKBACK_DAYS))].sort_values("day")
last = nx.drop_duplicates("user_id", keep="last").set_index("user_id")["score"]
sc = B["user_id"].map(last)
FB["answered NPS"] = sc.notna().astype(float)
FB["NPS promoter (9-10), of answers"] = np.where(sc.notna(), (sc >= 9).astype(float), np.nan)
FB["NPS detractor (0-6), of answers"] = np.where(sc.notna(), (sc <= 6).astype(float), np.nan)

BF = pd.concat([B, FB], axis=1)
cols = list(FB.columns)
PART_B = (BF.groupby("group")[cols].mean().T * 100).round(1).reindex(columns=["long-stayer", "long-tenure leaver"])
PART_B.insert(0, "kind", ACTIVITIES["kind"].reindex(PART_B.index).fillna("feedback"))
PART_B["stayer vs leaver (x)"] = (PART_B["long-stayer"] / PART_B["long-tenure leaver"]).round(2)
print(f"\nPART B: % doing each activity in the {OPS_LOOKBACK_DAYS} days before the reference day")
print(PART_B.to_string())
nps_mean = BF.assign(score=sc).groupby("group")["score"].agg(["count", "mean", "median"]).round(2)
print("\nNPS score in the look-back (latest answer):"); print(nps_mean.to_string())

# COMMAND ----------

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

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Charts

# COMMAND ----------

# =============================================================================
#  CHARTS: long-stayers vs the comparison group (run parts A and B first)
#    1. first year (part A): % in a typical 60-day window, long-stayers vs year-1 churners who were still with us
#    2. recent (part B): % in the 90 days before the reference day, long-stayers vs long-tenure leavers
#    3. app (part B): % using each app family in the 30 days before the reference day (decision period for leavers)
#    4. app check: the same, days 31-60 before (a month earlier): the groups look alike there
# =============================================================================
import matplotlib.pyplot as plt

GREY, BLUE, ORANGE = "#9aa0a6", "#1f77b4", "#ff7f0e"


def pair_bars(ax, df, a, b, title, la, lb):
    df = df[[a, b]].dropna().sort_values(a)
    y = np.arange(len(df))
    ax.barh(y + 0.2, df[a], height=0.4, color=BLUE, label=la)
    ax.barh(y - 0.2, df[b], height=0.4, color=ORANGE, label=lb)
    ax.set_yticks(y, df.index, fontsize=8)
    ax.set_xlabel("% of customers")
    ax.set_title(title, fontsize=10, loc="left")
    ax.legend(fontsize=8, loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    for i, (va, vb) in enumerate(zip(df[a], df[b])):
        ax.text(va, i + 0.2, f" {va:.1f}", va="center", fontsize=7, color=BLUE)
        ax.text(vb, i - 0.2, f" {vb:.1f}", va="center", fontsize=7, color=ORANGE)


fig, axes = plt.subplots(2, 2, figsize=(22, 18))
axes = axes.ravel()
pair_bars(axes[0], PART_A, "long-stayer", "year-1 churner", "1. First year: % in a 60-day window",
          "long-stayer", f"year-1 churner (stayed {CHURNER_GAP_DAYS}+ days after that window)")
pair_bars(axes[1], PART_B.drop(index=["NPS promoter (9-10), of answers", "NPS detractor (0-6), of answers"]),
          "long-stayer", "long-tenure leaver", f"2. Recent: % in the {OPS_LOOKBACK_DAYS} days before leaving / reference day",
          "long-stayer", "long-tenure leaver")
pair_bars(axes[2], FAM, "long-stayer", "long-tenure leaver", f"3. App, days 1-{APP_LOOKBACK_DAYS} before (leavers deciding)",
          "long-stayer", "long-tenure leaver")
pair_bars(axes[3], FAM_EARLY, "long-stayer", "long-tenure leaver", f"4. App, days {APP_EARLY[0]}-{APP_EARLY[1]} before (a month earlier)",
          "long-stayer", "long-tenure leaver")
plt.tight_layout()
plt.show()
