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
