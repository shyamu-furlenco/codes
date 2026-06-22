# Databricks Notebook — Cohort Retention Analysis
# Goal    : Track what % of customers (items) activated each month
#           are still active at month 1, 2, 3, 6, 9, 12, 18, 24
#           → find the "churn cliff" — the exact month where retention drops sharply
# Source  : furlenco_silver.order_management_systems_evolve.items
#           furlenco_silver.furbooks_evolve.revenue_recognitions (city_id)
# Output  : /Users/shyamu.yadav@furlenco.com/cohort_retention
#           /Users/shyamu.yadav@furlenco.com/cohort_retention_pivoted (matrix format)

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window
from datetime import date

spark.conf.set("spark.sql.session.timeZone", "Asia/Kolkata")

# COMMAND ----------
# DBTITLE 1,City Lookup

CITY_MAP = {
     1: "Bengaluru",    2: "Mumbai",       3: "Pune",         4: "Delhi",
     5: "Gurugram",     6: "Noida",        7: "Hyderabad",    8: "Chennai",
     9: "Goa",         10: "Ghaziabad",   11: "Faridabad",   12: "Jaipur",
    13: "Mysuru",      14: "Ahmedabad",   15: "Kolkata",     16: "Chandigarh",
    17: "Nashik",      18: "Vijayawada",  19: "Patiala",     20: "Meerut",
    21: "Panipat",     22: "Ambala",      23: "Sonipat",     24: "Karnal",
    25: "Hosur",       26: "Coimbatore",  27: "Gandhinagar", 28: "Lucknow",
    29: "Indore",
}
city_lookup = F.create_map(
    *[item for k, v in CITY_MAP.items() for item in (F.lit(k), F.lit(v))]
)

# COMMAND ----------
# DBTITLE 1,Step 1 — Cohort Base (last 24 months of activations)

today         = date.today()
curr_year     = today.year
curr_month    = today.month
cohort_cutoff = date(curr_year - 2, curr_month, 1).strftime("%Y-%m-%d")

cohort_base = (
    spark.table("furlenco_silver.order_management_systems_evolve.items")
    .filter(
        (F.col("acquisition_type") == "RENT")
        & F.col("activation_date").isNotNull()
        & ~F.col("state").isin("SWAPPED", "CANCELLED", "PURCHASED")
        & (F.col("activation_date") >= cohort_cutoff)
    )
    .withColumn("cohort_month", F.trunc("activation_date", "month"))
    .select("id", "user_id", "vertical", "activation_date", "pickup_date", "cohort_month")
    .cache()
)

print(f"Cohort base items: {cohort_base.count():,}")
print(f"Cohort window: {cohort_cutoff} → today")

# COMMAND ----------
# DBTITLE 1,Step 2 — Attach City from Revenue Recognitions

rr_city = (
    spark.table("furlenco_silver.furbooks_evolve.revenue_recognitions")
    .filter(
        (F.col("accountable_entity_type") == "ITEM")
        & F.col("deleted_at").isNull()
        & F.col("state").isin("PROCESSED", "FUTURE")
    )
    .groupBy("accountable_entity_id")
    .agg(F.first("city_id").alias("city_id"))
    .withColumnRenamed("accountable_entity_id", "item_id")
)

cohort_enriched = (
    cohort_base
    .join(rr_city, cohort_base["id"] == rr_city["item_id"], how="left")
    .withColumn("city_name", city_lookup[F.col("city_id")])
    .drop("item_id")
)

# COMMAND ----------
# DBTITLE 1,Step 3 — Duration Spine (months 0 to 24)

# We check retention at each of these durations since activation.
# Cross-joining a small list is efficient; broadcast ensures no shuffle.
CHECK_DURATIONS = [0, 1, 2, 3, 4, 5, 6, 9, 12, 15, 18, 21, 24]

duration_df = spark.createDataFrame(
    [(d,) for d in CHECK_DURATIONS], ["duration_months"]
)

# COMMAND ----------
# DBTITLE 1,Step 4 — Compute Retention at Each Duration

# Logic: an item is "retained" at duration D if:
#   - It has not been picked up yet (pickup_date IS NULL), OR
#   - It was picked up AFTER the check_date (activation_date + D months)
#
# check_date must be <= today (can't check future retention).

retention_raw = (
    cohort_enriched
    .join(F.broadcast(duration_df))      # cross join (no ON clause = cartesian)
    .withColumn(
        "check_date",
        F.add_months(F.col("activation_date"), F.col("duration_months")),
    )
    .filter(F.col("check_date") <= F.current_date())   # only observable durations
    .withColumn(
        "is_retained",
        F.col("pickup_date").isNull()
        | (F.col("pickup_date") > F.col("check_date")),
    )
)

# COMMAND ----------
# DBTITLE 1,Step 5a — Overall Cohort Retention

retention_overall = (
    retention_raw
    .groupBy("cohort_month", "duration_months")
    .agg(
        F.count("id").alias("cohort_size"),
        F.sum(F.col("is_retained").cast("int")).alias("retained_count"),
    )
    .withColumn(
        "retention_pct",
        F.round(F.col("retained_count") / F.col("cohort_size") * 100, 1),
    )
    .withColumn("segment_type", F.lit("overall"))
    .withColumn("segment_value", F.lit("ALL"))
    .orderBy("cohort_month", "duration_months")
)

display(retention_overall)

# COMMAND ----------
# DBTITLE 1,Step 5b — Cohort Retention by Vertical

retention_vertical = (
    retention_raw
    .groupBy("cohort_month", "duration_months", "vertical")
    .agg(
        F.count("id").alias("cohort_size"),
        F.sum(F.col("is_retained").cast("int")).alias("retained_count"),
    )
    .withColumn(
        "retention_pct",
        F.round(F.col("retained_count") / F.col("cohort_size") * 100, 1),
    )
    .withColumn("segment_type", F.lit("vertical"))
    .withColumnRenamed("vertical", "segment_value")
    .orderBy("cohort_month", "duration_months", "segment_value")
)

display(retention_vertical)

# COMMAND ----------
# DBTITLE 1,Step 5c — Cohort Retention by City

retention_city = (
    retention_raw
    .groupBy("cohort_month", "duration_months", "city_name")
    .agg(
        F.count("id").alias("cohort_size"),
        F.sum(F.col("is_retained").cast("int")).alias("retained_count"),
    )
    .withColumn(
        "retention_pct",
        F.round(F.col("retained_count") / F.col("cohort_size") * 100, 1),
    )
    .withColumn("segment_type", F.lit("city"))
    .withColumnRenamed("city_name", "segment_value")
    .orderBy("cohort_month", "duration_months", "segment_value")
)

display(retention_city)

# COMMAND ----------
# DBTITLE 1,Step 6 — Pivot: Classic Retention Matrix (Overall)

# Pivoted format: rows = cohort_month, columns = month_0, month_1, month_2, ...
# This is the classic heatmap format — makes the churn cliff immediately visible.

pivot_cols = [f"month_{d}" for d in CHECK_DURATIONS]

retention_pivoted = (
    retention_overall
    .withColumn("duration_label", F.concat(F.lit("month_"), F.col("duration_months").cast("string")))
    .groupBy("cohort_month", "cohort_size")
    .pivot("duration_label", [f"month_{d}" for d in CHECK_DURATIONS])
    .agg(F.first("retention_pct"))
    .orderBy("cohort_month")
)

print("=== RETENTION MATRIX (rows=cohort, cols=month since activation) ===")
display(retention_pivoted)

# COMMAND ----------
# DBTITLE 1,Step 7 — Churn Cliff Detection (where does retention drop most?)

# For each duration pair, compute the average drop in retention across all cohorts.
# Highest drop = the "cliff" where most customers churn.

churn_cliff = (
    retention_overall
    .withColumn(
        "prev_retention_pct",
        F.lag("retention_pct").over(
            Window.partitionBy("cohort_month").orderBy("duration_months")
        ),
    )
    .withColumn(
        "retention_drop_pct",
        F.round(F.col("prev_retention_pct") - F.col("retention_pct"), 1),
    )
    .filter(F.col("prev_retention_pct").isNotNull())
    .groupBy("duration_months")
    .agg(
        F.round(F.avg("retention_drop_pct"), 1).alias("avg_monthly_drop"),
        F.round(F.avg("retention_pct"), 1).alias("avg_retention_at_this_month"),
        F.count("cohort_month").alias("cohort_count"),
    )
    .orderBy("duration_months")
)

print("=== CHURN CLIFF — Where does retention drop most? ===")
print("Highest avg_monthly_drop = the month to target with retention campaigns")
display(churn_cliff)

# COMMAND ----------
# DBTITLE 1,Step 8 — Save All

SAVE_BASE = "/Users/shyamu.yadav@furlenco.com"

for df, name in [
    (retention_overall.union(retention_vertical).union(retention_city), "cohort_retention"),
    (retention_pivoted, "cohort_retention_pivoted"),
    (churn_cliff,       "cohort_churn_cliff"),
]:
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(f"{SAVE_BASE}/{name}")
    )
    print(f"Saved → {SAVE_BASE}/{name}")

# COMMAND ----------
# DBTITLE 1,How to Read These Outputs

print("""
HOW TO INTERPRET RESULTS
═══════════════════════

1. RETENTION MATRIX (cohort_retention_pivoted)
   • Each row = a cohort (e.g., customers who activated in Jan 2025)
   • Each column = months since activation (month_0=100%, month_3=?, month_6=?)
   • Look for columns with big drops — that's your churn cliff
   • Compare rows — are recent cohorts better or worse than older ones?

2. CHURN CLIFF (cohort_churn_cliff)
   • Sorted by duration_months
   • Highest avg_monthly_drop = the critical retention month
   • ACTION: Launch renewal campaigns / loyalty offers 1 month BEFORE this cliff

3. SEGMENTED RETENTION (cohort_retention where segment_type != 'overall')
   • Filter to segment_type='vertical' to compare furniture vs appliances
   • Filter to segment_type='city' to compare Bengaluru vs rest
   • Cities/verticals with higher month_6 retention = your best segments

NEXT STEPS (after running this)
────────────────────────────────
• Cross the cliff month with segmentation: does the cliff happen at the same
  month in all cities/verticals, or is it segment-specific?
• Compare cohorts before and after major pricing/product changes to see impact
""")
