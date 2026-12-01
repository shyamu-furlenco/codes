# =============================================================================
#  OPTIONAL BLOCK: CHATBOT (what the customer asked the in-app chatbot)   added 01-Dec-2026, version v12
#  TO DROP IT FROM THE MODEL: remove "chatbot" from CURRENT_BLOCKS in the Settings cell.
#  TO REMOVE IT COMPLETELY: delete this cell and remove "chatbot" from ALL_BLOCK_NAMES and CURRENT_BLOCKS.
#    source  : furlenco_analytics.chatbot_data.message_enriched (Gogo bot, data from 19-Aug-2026; business_id 16587).
#              Customer = auth_id (numeric) = SMS user_id. Only menu-button clicks (fixed labels) and the handover flag are used;
#              the label is matched inside Spark, no message text is read into pandas. Times are UTC, converted to IST days
#    features, all before the scoring day S:
#      chat_leave_intent      clicks on: returns related issue, place return request, plan cancellation, minimum tenure charges
#      chat_leave_days_since  days from the last such click to S (999 = never)
#      chat_product_problem   clicks on: product issue / service request, raise service request, damaged product received,
#                             status of service request
#      chat_billing           clicks on: billing & payments, outstanding / late fees, autopay failed, payment status, payment breakup
#      chat_handover          messages that handed the customer over to a human agent
#    caveat  : no chatbot data before 19-Aug-2026, so early scoring days of early joiners show 0
# =============================================================================
CHAT_BLOCK = "chatbot"
CHAT_FEATURES = ["chat_leave_intent", "chat_leave_days_since", "chat_product_problem", "chat_billing", "chat_handover"]
CHAT_TABLE = "furlenco_analytics.chatbot_data.message_enriched"
CHAT_GROUPS = {
    "leave": ["returns related issue", "place return request", "plan cancellation", "minimum tenure charges"],
    "problem": ["product issue/service request", "raise service request", "damaged product received", "status of service request"],
    "billing": ["billing & payments", "outstanding / late fees", "autopay failed", "payment status", "payment breakup"]}
# ---- spark reads ----
label_ = F.lower(F.trim(F.col("body_text")))
grp_ = F.when(F.col("is_handover_message") == True, F.lit("handover"))                    # noqa: E712 (Spark column)
for g_, labels_ in CHAT_GROUPS.items():
    grp_ = grp_.when((F.col("is_freeform") == False) & label_.isin(labels_), F.lit(g_))   # noqa: E712
chat_raw = (spark.table(CHAT_TABLE)
            .filter((F.col("business_id") == 16587) & (F.col("message_by") == "User") & F.col("auth_id").rlike("^[0-9]+$")
                    & (F.col("created_at") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1))))
            .select(F.col("auth_id").cast("bigint").alias("user_id"), F.col("created_at_with_seconds").alias("at_utc"), grp_.alias("grp"))
            .filter(F.col("grp").isNotNull())
            .join(cohort_sdf.select("user_id"), "user_id", "left_semi")
            .toPandas())
# ---- pandas from here: IST days after joining ----
acq_chat = k.set_index("user_id")["acquired"]
CHAT = chat_raw[chat_raw["user_id"].isin(acq_chat.index)].copy()
CHAT["day_n"] = ((ts(CHAT["at_utc"]) + IST).dt.normalize() - CHAT["user_id"].map(acq_chat)).dt.days
CHAT = CHAT[CHAT["day_n"].between(0, CHURN_DAYS)]


def build_chatbot(keys):
    """Chatbot features per (user_id, S) row of `keys`, from clicks on days before S."""
    cx = CHAT.merge(keys, on="user_id")
    cx = cx[cx["day_n"] < cx["S"]]
    g = lambda grp: cx[cx["grp"] == grp].groupby(["user_id", "S"]).size()
    lv = cx[cx["grp"] == "leave"]
    out = pd.DataFrame({"chat_leave_intent": g("leave"), "chat_product_problem": g("problem"), "chat_billing": g("billing"),
                        "chat_handover": g("handover"),
                        "chat_leave_days_since": (lv["S"] - lv["day_n"]).groupby([lv["user_id"], lv["S"]]).min()})
    out = out.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]]))
    out["chat_leave_days_since"] = out["chat_leave_days_since"].fillna(NEVER)
    return out.fillna(0).astype(int)[CHAT_FEATURES]


OPTIONAL_BLOCKS[CHAT_BLOCK] = {"features": CHAT_FEATURES, "build": build_chatbot}
print(f"chatbot: {len(CHAT):,} intent clicks / handovers from {CHAT['user_id'].nunique():,} customers, days 0-{CHURN_DAYS}: "
      + ", ".join(f"{g_} {n_:,}" for g_, n_ in CHAT["grp"].value_counts().items()))
print(f"block '{CHAT_BLOCK}' registered: {CHAT_FEATURES}")
