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
