# Databricks Notebook — MRR Last 24 Months
# Source : furlenco_silver.furbooks_evolve.revenue_recognitions
# Metric : taxableAmount (pre-GST) from monetary_components JSON
# Filters: state IN ('PROCESSED','FUTURE'), deleted_at IS NULL
# Bucket : start_date → month (3 levels: overall | city | vertical)
# Output : Delta table at /Users/shyamu.yadav@furlenco.com/mrr_24m

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window
from datetime import date

spark.conf.set("spark.sql.session.timeZone", "Asia/Kolkata")

# COMMAND ----------
# DBTITLE 1,Date Range (last 24 months, dynamic)

today         = date.today()
curr_year     = today.year
curr_month    = today.month

# 24 months = exactly 2 years back (same calendar month)
range_start   = date(curr_year - 2, curr_month, 1).strftime("%Y-%m-%d")
range_end     = date(curr_year,     curr_month, 1).strftime("%Y-%m-%d")  # exclusive

print(f"Window: {range_start}  →  {range_end} (exclusive)")

# COMMAND ----------
# DBTITLE 1,City Lookup (no dimension table in Databricks)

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
# DBTITLE 1,Schema Check

spark.table("furlenco_silver.furbooks_evolve.revenue_recognitions").printSchema()

# COMMAND ----------
# DBTITLE 1,Base DataFrame

base = (
    spark.table("furlenco_silver.furbooks_evolve.revenue_recognitions")
    .filter(
        F.col("state").isin("PROCESSED", "FUTURE")
        & F.col("deleted_at").isNull()
        & (F.col("start_date") >= range_start)
        & (F.col("start_date") <  range_end)
    )
    # If monetary_components is a struct in your cluster, replace with:
    # F.col("monetary_components.taxableAmount").cast("double")
    .withColumn(
        "taxable_amount",
        F.coalesce(
            F.get_json_object(F.col("monetary_components"), "$.taxableAmount").cast("double"),
            F.lit(0.0),
        ),
    )
    .withColumn("month_start", F.trunc("start_date", "month"))
    .withColumn("city_name",   city_lookup[F.col("city_id")])
    .cache()
)

print(f"Base row count: {base.count():,}")

# COMMAND ----------
# DBTITLE 1,Level 1 — Overall MRR

mrr_overall = (
    base
    .groupBy("month_start")
    .agg(F.round(F.sum("taxable_amount"), 2).alias("mrr"))
    .withColumn("level",           F.lit("overall"))
    .withColumn("dimension",       F.lit("all"))
    .withColumn("dimension_value", F.lit("ALL"))
)

# COMMAND ----------
# DBTITLE 1,Level 2 — MRR by City

mrr_city = (
    base
    .groupBy("month_start", "city_name")
    .agg(F.round(F.sum("taxable_amount"), 2).alias("mrr"))
    .withColumn("level",     F.lit("city"))
    .withColumn("dimension", F.lit("city"))
    .withColumnRenamed("city_name", "dimension_value")
)

# COMMAND ----------
# DBTITLE 1,Level 3 — MRR by Vertical

mrr_vertical = (
    base
    .groupBy("month_start", "vertical")
    .agg(F.round(F.sum("taxable_amount"), 2).alias("mrr"))
    .withColumn("level",     F.lit("vertical"))
    .withColumn("dimension", F.lit("vertical"))
    .withColumnRenamed("vertical", "dimension_value")
)

# COMMAND ----------
# DBTITLE 1,Union + MoM Growth (overall level only)

combined = (
    mrr_overall
    .unionByName(mrr_city)
    .unionByName(mrr_vertical)
    .select("month_start", "level", "dimension", "dimension_value", "mrr")
    .orderBy("month_start", "level", "dimension_value")
)

mom_window = Window.partitionBy("level", "dimension_value").orderBy("month_start")

final_df = combined.withColumn(
    "mrr_mom_pct",
    F.when(
        (F.col("level") == "overall") & (F.lag("mrr").over(mom_window) > 0),
        F.round(
            (F.col("mrr") - F.lag("mrr").over(mom_window))
            / F.lag("mrr").over(mom_window) * 100,
            2,
        ),
    ).otherwise(F.lit(None).cast("double")),
)

display(final_df)

# COMMAND ----------
# DBTITLE 1,Save as Delta Table

SAVE_PATH = "/Users/shyamu.yadav@furlenco.com/mrr_24m"

(
    final_df
    .write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save(SAVE_PATH)
)

saved_count = spark.read.format("delta").load(SAVE_PATH).count()
print(f"Saved {saved_count:,} rows  →  {SAVE_PATH}")

# COMMAND ----------
# DBTITLE 1,Sanity Check — Overall MRR trend

display(
    spark.read.format("delta").load(SAVE_PATH)
    .filter(F.col("level") == "overall")
    .orderBy("month_start")
    .select("month_start", "mrr", "mrr_mom_pct")
)
