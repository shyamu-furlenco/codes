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
