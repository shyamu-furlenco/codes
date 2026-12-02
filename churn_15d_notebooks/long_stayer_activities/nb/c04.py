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
