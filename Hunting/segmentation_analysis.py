# Databricks Notebook — Customer Segmentation Analysis (Tenure)
# Goal    : Find which customer segments have longer actual tenure
#           to identify where to focus retention efforts
# Source  : furlenco_silver.order_management_systems_evolve.items
#           furlenco_silver.furbooks_evolve.revenue_recognitions (city_id)
# Metric  : actual_tenure_months = activation_date → pickup_date (or today if still active)
# Output  : /Users/shyamu.yadav@furlenco.com/segmentation_analysis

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
# DBTITLE 1,Step 1 — Base Items

# Only RENT items that were actually activated.
# Exclude SWAPPED (product replaced, customer continued — would double-count tenure).
# Exclude CANCELLED (order never delivered) and PURCHASED (buyout, not rental churn).
items_base = (
    spark.table("furlenco_silver.order_management_systems_evolve.items")
    .filter(
        (F.col("acquisition_type") == "RENT")
        & F.col("activation_date").isNotNull()
        & ~F.col("state").isin("SWAPPED", "CANCELLED", "PURCHASED")
    )
    .withColumn(
        # Actual months from activation to return (or today if still active)
        "actual_tenure_months",
        F.round(
            F.months_between(
                F.coalesce(F.col("pickup_date"), F.current_date()),
                F.col("activation_date"),
            ),
            1,
        ),
    )
    .withColumn(
        # True = item was returned (churned), False = still active
        "is_churned",
        F.col("pickup_date").isNotNull(),
    )
    .withColumn(
        # Bucket contractual tenure into readable groups
        "contractual_tenure_bucket",
        F.when(F.col("tenure_in_months") <= 3,  "≤3M")
         .when(F.col("tenure_in_months") <= 6,  "4-6M")
         .when(F.col("tenure_in_months") <= 12, "7-12M")
         .otherwise("12M+"),
    )
    .withColumn(
        # NPA flag (currently_npa is BOOLEAN in Delta, adjust cast if needed)
        "is_npa",
        F.col("currently_npa").cast("boolean"),
    )
    .withColumn(
        "is_autopay",
        F.col("is_autopay_enabled").cast("boolean"),
    )
    .cache()
)

print(f"Base items: {items_base.count():,}")

# COMMAND ----------
# DBTITLE 1,Step 2 — Bundle Size (items per order)

# Bundle size = how many items the customer ordered together.
# More items = higher switching cost = hypothesis: longer tenure.
bundle_sizes = (
    spark.table("furlenco_silver.order_management_systems_evolve.items")
    .filter(F.col("acquisition_type") == "RENT")
    .groupBy("order_id")
    .agg(F.count("id").alias("bundle_size"))
    .withColumn(
        "bundle_size_bucket",
        F.when(F.col("bundle_size") == 1, "1 item")
         .when(F.col("bundle_size") <= 3,  "2-3 items")
         .otherwise("4+ items"),
    )
)

# COMMAND ----------
# DBTITLE 1,Step 3 — City from Revenue Recognitions

# items table has no direct city_id column.
# Revenue recognitions carry city_id per item — use first() to deduplicate.
# NOTE: accountable_entity_type value for items — verify this on your cluster.
#       Likely 'ITEM' but could differ based on ETL. Run:
#       display(spark.table("...revenue_recognitions").select("accountable_entity_type").distinct())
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

# COMMAND ----------
# DBTITLE 1,Step 4 — Enrich Items

enriched = (
    items_base
    .join(bundle_sizes.select("order_id", "bundle_size", "bundle_size_bucket"), on="order_id", how="left")
    .join(rr_city, items_base["id"] == rr_city["item_id"], how="left")
    .withColumn("city_name", city_lookup[F.col("city_id")])
    .drop("item_id")
)

# COMMAND ----------
# DBTITLE 1,Step 5 — Segmentation Helper

def segment_metrics(df, group_cols, label):
    """Compute tenure and churn metrics per segment."""
    result = (
        df.groupBy(*group_cols)
        .agg(
            F.count("id").alias("total_items"),
            F.countDistinct("user_id").alias("unique_customers"),
            F.round(F.avg("actual_tenure_months"), 1).alias("avg_tenure_months"),
            F.round(F.percentile_approx("actual_tenure_months", 0.5), 1).alias("median_tenure_months"),
            F.round(
                F.sum(F.col("is_churned").cast("int")) / F.count("id") * 100, 1
            ).alias("churn_rate_pct"),
            F.round(F.avg("bundle_size"), 1).alias("avg_bundle_size"),
        )
        .withColumn("segment_type", F.lit(label))
        .orderBy(F.col("avg_tenure_months").desc())
    )
    return result

# COMMAND ----------
# DBTITLE 1,Step 6 — Run All Segments

seg_city            = segment_metrics(enriched, ["city_name"],                        "city")
seg_vertical        = segment_metrics(enriched, ["vertical"],                          "vertical")
seg_tenure_contract = segment_metrics(enriched, ["contractual_tenure_bucket"],         "contractual_tenure")
seg_bundle          = segment_metrics(enriched, ["bundle_size_bucket"],                "bundle_size")
seg_autopay         = segment_metrics(enriched, ["is_autopay"],                        "autopay")
seg_city_vertical   = segment_metrics(enriched, ["city_name", "vertical"],             "city x vertical")
seg_vertical_tenure = segment_metrics(enriched, ["vertical", "contractual_tenure_bucket"], "vertical x contractual_tenure")

# COMMAND ----------
# DBTITLE 1,Step 7 — Display Key Segments

print("=== BY CITY ===")
display(seg_city)

print("=== BY VERTICAL ===")
display(seg_vertical)

print("=== BY CONTRACTUAL TENURE ===")
display(seg_tenure_contract)

print("=== BY BUNDLE SIZE ===")
display(seg_bundle)

print("=== BY AUTOPAY ===")
display(seg_autopay)

print("=== CITY × VERTICAL ===")
display(seg_city_vertical)

print("=== VERTICAL × CONTRACTUAL TENURE ===")
display(seg_vertical_tenure)

# COMMAND ----------
# DBTITLE 1,Step 8 — Save All Segments

SAVE_PATH = "/Users/shyamu.yadav@furlenco.com/segmentation_analysis"

# Union all single-dimension segments for one flat Delta table
def add_dimension_cols(df, dim_cols, label):
    return (
        df
        .withColumn("segment_type", F.lit(label))
        .withColumn("dimension_values",
            F.concat_ws(" | ", *[F.coalesce(F.col(c).cast("string"), F.lit("NULL")) for c in dim_cols])
        )
        .select(
            "segment_type", "dimension_values",
            "total_items", "unique_customers",
            "avg_tenure_months", "median_tenure_months",
            "churn_rate_pct", "avg_bundle_size",
        )
    )

final_segments = (
    add_dimension_cols(seg_city,            ["city_name"],                  "city")
    .union(add_dimension_cols(seg_vertical,        ["vertical"],            "vertical"))
    .union(add_dimension_cols(seg_tenure_contract, ["contractual_tenure_bucket"], "contractual_tenure"))
    .union(add_dimension_cols(seg_bundle,          ["bundle_size_bucket"],  "bundle_size"))
    .union(add_dimension_cols(seg_autopay,         ["is_autopay"],          "autopay"))
    .union(add_dimension_cols(seg_city_vertical,   ["city_name", "vertical"], "city x vertical"))
    .union(add_dimension_cols(seg_vertical_tenure, ["vertical", "contractual_tenure_bucket"], "vertical x contractual_tenure"))
)

(
    final_segments
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save(SAVE_PATH)
)

print(f"Saved {final_segments.count():,} rows → {SAVE_PATH}")
print("\nHow to read insights:")
print("  High avg_tenure + low churn_rate  = retain-and-acquire segment")
print("  Low avg_tenure + high churn_rate  = intervention needed segment")
