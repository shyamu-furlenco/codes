# =============================================================================
#  OPTIONAL BLOCK: PAYMENT HEALTH (autopay and monthly-rent payments)   added 01-Dec-2026, version v12
#  TO DROP IT FROM THE MODEL: remove "payment health" from CURRENT_BLOCKS in the Settings cell.
#  TO REMOVE IT COMPLETELY: delete this cell and remove "payment health" from ALL_BLOCK_NAMES and CURRENT_BLOCKS.
#    source  : payments service (gringotts): autopay_mandates and payments (monthly rental only, payment_type 2). Status codes
#              from the gringotts code: mandate 0 new, 1 initiated, 2 active, 3 cancelled, 4 rejected, 5 paused; payment
#              0 incomplete, 1 failed, 2 completed, 3 expired. All times converted to IST days after joining
#    as of S : today's status is never used on its own. A status counts only if it was reached before S (its time is before S)
#    features, all before the scoring day S:
#      autopay_active_at_S     1 if a rental autopay mandate was created before S and was active on S: still active today
#                              and activated before S, or cancelled / paused only on or after S (never-activated ones excluded)
#      autopay_turned_off      mandates switched off before S by the customer or after repeated charge failures (replaced by a
#                              newer mandate does not count)
#      rent_payment_failed     monthly-rent payments that failed before S
#      rent_payment_expired    monthly-rent payment links that expired unpaid before S
#      rent_paid_days_since    days from the last completed monthly-rent payment to S (999 = none)
#    why     : the dues and autopay PAGES show interest; these show what actually happened to the money
# =============================================================================
PAY_BLOCK = "payment health"
PAY_FEATURES = ["autopay_active_at_S", "autopay_turned_off", "rent_payment_failed", "rent_payment_expired", "rent_paid_days_since"]
MANDATES, PAYMENTS = "furlenco_silver.gringotts_evolve.autopay_mandates", "furlenco_silver.gringotts_evolve.payments"
since_pay = d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=62))
# ---- spark reads ----
mandates_raw = (spark.table(MANDATES).filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("created_at") >= since_pay))
                .join(cohort_sdf.select("user_id"), "user_id", "left_semi")
                .select("user_id", F.col("id").alias("mandate_id"), "status", "deactivation_agent", "created_at",
                        "status_updated_at", "deactivated_at")
                .toPandas())
payments_raw = (spark.table(PAYMENTS).filter((F.col("payment_type") == 2) & (F.col("created_at") >= since_pay))
                .join(cohort_sdf.select("user_id"), "user_id", "left_semi")
                .select("user_id", F.col("id").alias("payment_id"), "status", "created_at", "status_updated_at")
                .toPandas())
# ---- pandas from here: IST days after joining ----
acq_pay = k.set_index("user_id")["acquired"]
pay_day = lambda s_, uid: ((ts(s_) + IST).dt.normalize() - uid.map(acq_pay)).dt.days
MAND = mandates_raw[mandates_raw["user_id"].isin(acq_pay.index)].copy()
for col in ["created_at", "status_updated_at", "deactivated_at"]:
    MAND[col.replace("_at", "_n")] = pay_day(MAND[col], MAND["user_id"])
MAND = MAND[~MAND["status"].isin([0, 1, 4]) & (MAND["deactivation_agent"] != 7)]          # never active: new, initiated, rejected, cleanup
PAYS = payments_raw[payments_raw["user_id"].isin(acq_pay.index)].copy()
PAYS["status_updated_n"] = pay_day(PAYS["status_updated_at"], PAYS["user_id"])
PAYS = PAYS[PAYS["status_updated_n"].notna()]


def build_payment_health(keys):
    """Payment-health features per (user_id, S) row of `keys`, from what was known before S."""
    mx = MAND.merge(keys, on="user_id")
    mx = mx[mx["created_n"] < mx["S"]]
    active = (((mx["status"] == 2) & (mx["status_updated_n"] < mx["S"]))
              | (mx["status"].isin([3, 5]) & (mx["deactivated_n"] >= mx["S"])))
    off = mx["deactivation_agent"].isin([0, 5]) & (mx["deactivated_n"] < mx["S"])
    px = PAYS.merge(keys, on="user_id")
    px = px[px["status_updated_n"] < px["S"]]
    g = lambda df, m: df[m].groupby(["user_id", "S"]).size()
    out = pd.DataFrame({"autopay_active_at_S": g(mx, active).clip(upper=1), "autopay_turned_off": g(mx, off),
                        "rent_payment_failed": g(px, px["status"] == 1), "rent_payment_expired": g(px, px["status"] == 3)})
    paid = px[px["status"] == 2]
    out = out.join((paid["S"] - paid["status_updated_n"]).groupby([paid["user_id"], paid["S"]]).min().rename("rent_paid_days_since"),
                   how="outer")
    out = out.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]]))
    out["rent_paid_days_since"] = out["rent_paid_days_since"].fillna(NEVER)
    return out.fillna(0).astype(int)[PAY_FEATURES]


OPTIONAL_BLOCKS[PAY_BLOCK] = {"features": PAY_FEATURES, "build": build_payment_health}
print(f"payment health: {len(MAND):,} autopay mandates that were ever active ({MAND['user_id'].nunique():,} customers); "
      f"{len(PAYS):,} monthly-rent payments ({PAYS['user_id'].nunique():,} customers)")
print(f"block '{PAY_BLOCK}' registered: {PAY_FEATURES}")
