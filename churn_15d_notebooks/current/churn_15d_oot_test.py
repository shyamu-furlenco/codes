# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_oot_test: does the model hold on later joiners? (out-of-time test)
# MAGIC **Question:** the current model, trained on **July + August** joiners, does it keep its precision, recall and PR-AUC on
# MAGIC **September** joiners, who played no part in building it? Tested on the first weekly scores (`TEST_SCORING_DAYS`,
# MAGIC days 14, 21, 28, 35 after joining).
# MAGIC
# MAGIC **Built from `churn_15d_model` v14 on 03-Dec-2026** (same data, eligibility, label, features and model settings, copied). If the
# MAGIC model's features or settings change, regenerate this notebook. It never changes the main notebooks.
# MAGIC
# MAGIC **How to use:** Run all. Only the Settings cell is meant to be edited (training / test months, test scoring days).
# MAGIC
# MAGIC **Scores are tracked in MLflow** (`churn_15d_oot_experiment` in this folder), one run per run of this notebook, with the
# MAGIC **same metric names as `churn_15d_model`** (1_pr_auc .. 13_recall_top1), measured on the **test months**. The matching in-time
# MAGIC numbers (July + August, same scoring days, 4-fold) are logged as `intime_...`, so each run shows both. The last cell lists every run.
# MAGIC
# MAGIC **How to read it:**
# MAGIC * A row counts only once its answer is final (30 days after its 15-day window). The coverage table shows how many final
# MAGIC   rows each month has per scoring day. October joiners are not tested yet: their first-35-day rows become final through
# MAGIC   January; then add "2026-10" to TEST_MONTHS (or test it on its own).
# MAGIC * Early scoring days have the lowest churn (about 1-1.5%), so precision here is lower than the main model's (which also scores
# MAGIC   days 49-84). Compare the test with the **in-time numbers on the same days**, not with `churn_15d_model`'s headline.
# MAGIC * **Like for like:** the test rows are scored by the same 4 fold models that produce the in-time numbers, with the same features,
# MAGIC   settings, eligibility, label rule and scoring days; pooled in-time rows match the test's mix of scoring days. The notebook prints
# MAGIC   this check ("LIKE-FOR-LIKE CHECK") and logs it as `comparison_setup.csv`.
# MAGIC * Every test number per scoring day has a **90% interval** (bootstrap over test customers). "Holds" = the in-time value lies inside it.

# COMMAND ----------

# =============================================================================
#  1. SETTINGS: the only cell you normally edit
# =============================================================================
VERSION = "v14"                                      # the churn_15d_model version whose code this notebook copies
CHANGE = "Out-of-time test: train July + August joiners, test September joiners on scoring days 14-35"

# cohort: customers whose first rental item was delivered or activated in these dates
ACQ_FROM, ACQ_TO = "2026-07-01", "2026-10-31"          # every month used below (the feature table is built once for all)
TRAIN_MONTHS = ["2026-07", "2026-08"]                # joining months the model is trained on (all scoring days, as churn_15d_model)
TEST_MONTHS = ["2026-09"]                            # later joining month(s) it is tested on (never used for training)
TEST_SCORING_DAYS = [14, 21, 28, 35]                 # scoring days measured on the test months (first 4 weekly scores)
N_BOOT = 200                                         # bootstrap resamples for the 90% intervals

# feature blocks the CURRENT model uses. Every block is always built; leave one out here to drop it from the model
ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions"]
CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions"]
# the version the current model is compared with (no-harm check: the current model must be equal or better on every metric)
REFERENCE_NAME = "v13"
REFERENCE_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]

# label rules
WINDOW = 15                     # churn request on days S .. S+14 after the scoring day S
LABEL_BUFFER_DAYS = 30          # a label counts only 30 days after its window (pickups show up late)
SCORING_DAYS = list(range(14, 85, 7))  # days after joining on which every customer is scored: 14, 21, ... 84 (up to v10.1: 15, 30, 45, 60, 75)

# where each run is logged
MLFLOW_EXPERIMENT = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/churn_15d_oot_experiment"   # separate from the main model
LOG_RUN = True                                 # every run is logged to MLflow (only when no sanity check failed)

assert set(TEST_SCORING_DAYS) <= set(SCORING_DAYS), "TEST_SCORING_DAYS must be scoring days"
assert not set(TRAIN_MONTHS) & set(TEST_MONTHS), "training and test months overlap"
assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES) and set(REFERENCE_BLOCKS) <= set(ALL_BLOCK_NAMES), "unknown block name"
print(f"settings: {VERSION} | cohort {ACQ_FROM}..{ACQ_TO} | current blocks: {', '.join(CURRENT_BLOCKS) or 'none'} | "
      f"compared with {REFERENCE_NAME} | scoring days {SCORING_DAYS} | window {WINDOW} days | label wait {LABEL_BUFFER_DAYS} days | log to MLflow: {LOG_RUN}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Data and features
# MAGIC Each cell starts with a comment that states its rules. Every feature is measured **as of the scoring day S**: only what
# MAGIC happened (and was recorded) before S counts. What every column means: the feature dictionary in `churn_15d_history`.
# MAGIC
# MAGIC | Cell | Builds |
# MAGIC |---|---|
# MAGIC | Setup | the cohort, each customer's joining day and churning request (the outcome) |
# MAGIC | App events | return-flow and dues events per day, and the deepest return step |
# MAGIC | Service requests | product concerns: submitted, still open, service visit, replacement, reopened |
# MAGIC | Days since joining | the scoring day itself (lock-ins end about day 91) |
# MAGIC | Checkout facts, upsell orders | what was bought at joining, and live orders placed after joining |
# MAGIC | App behaviour | autopay / renewal pages, tenure extension, shopping |
# MAGIC | Account actions | renewal commitment, bundle break, buy-out pricing, autopay switched off (v14) |
# MAGIC | Eligibility | who is scored on each day (still holds an item that is not under a placed return request) |
# MAGIC | Feature table | one row per customer per scoring day: features, label, and whether the label is final |
# MAGIC | Model helpers | the scoring functions used by the sanity checks, the results and `churn_15d_checks` |

# COMMAND ----------

# =============================================================================
#  SETUP: joiners between ACQ_FROM and ACQ_TO (Settings), their outcome within 90 days, and who is measured in each month
#    acquired   = first rental item (not cancelled) delivered or activated between ACQ_FROM and ACQ_TO
#    churned    = placed the return request behind their first FULL pickup within 90 days of joining
#    decision day = the day of that request (the pickup may come later, a median 4 days after)
#    measured   = customers with a MoEngage id who are still undecided when the month starts
# =============================================================================
import numpy as np
import pandas as pd
from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")   # toPandas() returns UTC timestamps
pd.set_option("display.width", 220)

COHORT_TAG = ACQ_FROM[:7] if ACQ_FROM[:7] == ACQ_TO[:7] else f"{ACQ_FROM[:7]}..{ACQ_TO[:7]}"   # cohort name, e.g. 2026-07..2026-08
CHURN_DAYS = 90
BUCKETS = {"M1": (0, 30), "M2": (31, 60), "M3": (61, 90)}       # days after joining, both ends included
MONTHS = list(BUCKETS)
OUTCOMES = ["churned within 90 days", "not churned"]
IST = pd.Timedelta(minutes=330)
ITEMS = "furlenco_silver.order_management_systems_evolve.items"
RETURNS = "furlenco_silver.order_management_systems_evolve.returns"
CHURN = "furlenco_gold.analytics.rental_churn_query"
MOE_EVENTS, MOE_USERS = "furlenco_silver.moengage.moengage_events", "furlenco_silver.moengage.moengage_users"
d = lambda x: pd.Timestamp(x).date().isoformat()
OPTIONAL_BLOCKS = {}   # optional feature blocks register here (e.g. the service-request cell); empty = none in use


def ts(s):
    """Spark TIMESTAMP (UTC) -> naive pandas UTC datetime."""
    s = pd.to_datetime(s)
    return s.dt.tz_convert("UTC").dt.tz_localize(None) if s.dt.tz is not None else s


# ---- read: cohort, MoEngage ids, and the request behind each FULL pickup ----
refreshed = spark.table(CHURN).select(F.max("refreshed_at")).toPandas().iloc[0, 0]
DATA_END = pd.Timestamp(refreshed).normalize() - pd.Timedelta(days=1)        # last full day of pickups

rental = (F.col("vertical") == "FURLENCO_RENTAL") & (F.col("state") != "CANCELLED")
cohort_sdf = (spark.table(ITEMS).filter(rental).groupBy("user_id")
              .agg(F.least(F.min("delivery_date"), F.min("activation_date")).alias("acquired"))
              .filter((F.col("acquired") >= ACQ_FROM) & (F.col("acquired") <= ACQ_TO)))
cohort = cohort_sdf.toPandas()

moe_users = (spark.table(MOE_USERS).select("moengage_user_id", "user_id")
             .join(cohort_sdf.select("user_id"), "user_id", "left_semi"))
moe_ids = set(moe_users.select("user_id").distinct().toPandas()["user_id"])

# churn view and items both have user_id: rename the cohort side before the join
cohort_item_ids = (spark.table(ITEMS).filter(rental).join(cohort_sdf.select("user_id"), "user_id", "left_semi")
                   .select(F.col("id").alias("item_ids"), F.col("user_id").alias("cohort_user_id")))
full_req = (spark.table(CHURN)
            .filter((F.col("rnk") == 1) & (F.col("Transaction_type") == "return_item") & (F.col("churn_flag") == "FULL")
                    & (F.col("pickup_date") >= ACQ_FROM))
            .join(cohort_item_ids, "item_ids")
            .join(spark.table(RETURNS).select(F.col("id").alias("transaction_id"), F.col("created_at").alias("requested_at")),
                  "transaction_id")
            .select(F.col("cohort_user_id").alias("user_id"), "pickup_date", "requested_at").toPandas())

# ---- outcome per customer ----
c = cohort.assign(acquired=pd.to_datetime(cohort["acquired"]))
fr = full_req.assign(pickup_date=pd.to_datetime(full_req["pickup_date"]),
                     decision_day=(ts(full_req["requested_at"]) + IST).dt.normalize())
fr = fr.merge(c[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first_churn = (fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort")
               .drop_duplicates("user_id").set_index("user_id"))                   # first FULL pickup and its request

k = c[["user_id", "acquired"]].copy()
k["has_moengage_id"] = k["user_id"].isin(moe_ids)
k["request_day_n"] = (k["user_id"].map(first_churn["decision_day"]) - k["acquired"]).dt.days
k["outcome"] = np.where(k["request_day_n"].between(0, CHURN_DAYS), OUTCOMES[0], OUTCOMES[1])
churner = k["outcome"] == OUTCOMES[0]
k["decision_day_n"] = k["request_day_n"].where(churner)
k["pickup_day_n"] = (k["user_id"].map(first_churn["pickup_date"]) - k["acquired"]).dt.days.where(churner)   # FULL pickup (v10)
for b, (start, end) in BUCKETS.items():                     # still undecided at the start of the month
    k[f"in_{b}"] = ~churner | (k["decision_day_n"] > start)
seen = k[k["has_moengage_id"]].copy()


def measured(b, o):
    """Customers of outcome o measured in month b (MoEngage id, still undecided when the month starts)."""
    return seen[(seen["outcome"] == o) & seen[f"in_{b}"]]


n_ch = int(churner.sum())
print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} customers joined {ACQ_FROM} .. {ACQ_TO}; {n_ch:,} ({n_ch / len(k):.1%}) churned "
      f"within {CHURN_DAYS} days; {len(seen):,} have a MoEngage id; "
      f"{(k['acquired'] + pd.Timedelta(days=CHURN_DAYS) > DATA_END).sum():,} have not reached day {CHURN_DAYS} yet")


# COMMAND ----------

# =============================================================================
#  APP EVENTS: daily event counts per customer, days 0-90 after joining (run the setup cell first)
#    families     : return flow and dues, exact MoEngage event names (same groups as the presentation notebook)
#    return steps : how far into the return flow the customer got, in the order the app shows the screens
#                   (checked on sessions that ended in a submission: median seconds before the success page
#                    1 -138s, 2 -118s, 3 -99s, 4 -93s, 5 -69s to -5s)
#                   the submission itself (Return Success Page Opened) is NOT a step; days with a submission are left
#                   out of the step table, so depth only comes from return flows the customer did not submit
#                   'Returns Scratch Card Scratched' is left out: 30% of the days it fires have no return-flow event
#    counted inside Spark per customer, event, IST day and export day; only those daily counts come into pandas
#    avail_n : day (after joining) the event was exported by MoEngage; a feature on day S only uses events exported before
#              S (avail_n < S), as a live run would (99.4% are exported by the next day)
# =============================================================================
FEATURE_FAMILIES = {
    "return flow": ['Return Products Screen Opened', 'Return Products Proceed Clicked', 'Return Reason Selected', 'Returns PSMT Pop Up Displayed', 'Returns PSMT Pop Up Clicked'],
    "dues": ['Outstanding Settlements Page Opened', 'Pay Now Button Clicked', 'Outstanding Payment Failed']}
FAMS = list(FEATURE_FAMILIES)
SLUG = {f: f.replace(" ", "_") for f in FAMS}

RETURN_STEPS = {
    1: ("1 opened the return screen", ['Return Products Screen Opened', 'Returns PSMT Pop Up Displayed', 'Returns PSMT Pop Up Clicked']),
    2: ("2 selected items", ['Return Products Proceed Clicked']),
    3: ("3 selected a reason", ['Return Reason Selected']),
    4: ("4 saw the retention pitch", ['Retention Pitch Loaded', 'Retention Pitch Widgets Loaded', 'Returns Scratch Card CTA Apply offer Clicked']),
    5: ("5 declined the offers / pickup quote", ['Returns Scratch Card CTA Returns Products Clicked', 'TTO Pitch Screen Return Item CTA clicked',
                                               'Return Settlements Page Opened', 'Return Slot Selected'])}
SUBMITTED = "Return Success Page Opened"
STEP_OF = {e: s for s, (_, names) in RETURN_STEPS.items() for e in names}
STEP_NAME = {0: "0 never opened"} | {s: name for s, (name, _) in RETURN_STEPS.items()}
FAMILY_OF = {e: f for f, names in FEATURE_FAMILIES.items() for e in names}
ALL_EVENTS = sorted(set(FAMILY_OF) | set(STEP_OF) | {SUBMITTED})

ev_daily = (spark.table(MOE_EVENTS)
            .select("moengage_user_id", "event", "event_timestamp", "export_day")
            .filter(F.col("event").isin(ALL_EVENTS)
                    & (F.col("export_day") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                    & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))))
            .join(moe_users, "moengage_user_id")
            .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
            .groupBy("user_id", "event", "day", "export_day").agg(F.count("*").alias("events"))
            .toPandas())

# ---- pandas from here: keep days 0-90 after joining, customers with a MoEngage id ----
evd = ev_daily.assign(day=pd.to_datetime(ev_daily["day"])).merge(k[["user_id", "acquired"]], on="user_id")
evd["day_n"] = (evd["day"] - evd["acquired"]).dt.days
evd["avail_n"] = (pd.to_datetime(evd["export_day"]) - evd["acquired"]).dt.days
evd = evd[evd["day_n"].between(0, CHURN_DAYS) & (evd["day"] <= DATA_END) & evd["user_id"].isin(seen["user_id"])]

# families: daily counts per customer and family (same as before)
ev = (evd.assign(family=evd["event"].map(FAMILY_OF)).dropna(subset=["family"])
      .groupby(["user_id", "family", "day_n", "avail_n"], as_index=False)["events"].sum())

# return steps: deepest step per customer-day and export day. Days with a submission are left out in the feature cell, AS OF
# EACH SCORING DAY: a submission hides that day's steps only once the submission itself was exported before S (v10)
SUBMITS = evd.loc[evd["event"] == SUBMITTED].groupby(["user_id", "day_n"], as_index=False)["avail_n"].min()
steps = (evd.assign(step=evd["event"].map(STEP_OF)).dropna(subset=["step"])
         .groupby(["user_id", "day_n", "avail_n"], as_index=False)["step"].max().astype({"step": int}))

print(f"{len(ev):,} customer-family-days ({ev['events'].sum():,} events) for {ev['user_id'].nunique():,} customers, days 0-{CHURN_DAYS}")
print(ev.groupby("family")["user_id"].nunique().rename("customers who used it").reindex(FAMS).to_string())
print(f"\nreturn steps: {len(steps):,} customer-day rows, {steps['user_id'].nunique():,} customers; "
      f"{len(SUBMITS):,} customer-days with a submission (left out as of each scoring day)")
print(steps.groupby("user_id")["step"].max().map(STEP_NAME).value_counts().sort_index()
      .rename("customers by deepest step (days 0-90)").to_string())


# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: SERVICE REQUESTS (product concerns the customer raised)   added 19-Nov-2026, version v6
#  (run the setup and app-events cells first; the feature-table cell below picks this block up)
#
#  TO DROP IT FROM THE MODEL: remove "service requests" from CURRENT_BLOCKS in the Settings cell. The block is still
#  built, so the previous version and churn_15d_checks can be compared with and without it.
#
#    source   : SMS product_concerns (the customer reports a problem with a product in the app) and their state changes
#               in state_transitions. The SMS `services` table only holds the agent-created visits behind these concerns
#               (179 August joiners), so the concern and its states are used: SERVICE_REQUIRED = a service visit was needed
#    dates    : from state changes, never the concern's current state or resolved_at (both leak the future); IST days
#               after joining, days 0-90. A concern counts from the day it was SUBMITTED (UNDER_REVIEW)
#    removed  : every concern that moved SURVEY_RESPONSE_AWAITED -> CANCELLED (a draft the customer abandoned; about half of
#               all concerns), even if it was submitted afterwards (a few are cancelled and submitted 2 seconds apart)
#    features, all from concerns submitted BEFORE the scoring day S:
#      concern_submitted        number of concerns submitted
#      concern_days_since_last  days from the last submitted concern to S (999 = never)
#      concern_open_at_S        submitted concerns whose last state change before S is not ADDRESSED, REJECTED or
#                               CANCELLED (so a concern reopened after closing counts as open again; v9)
#      service_required         concerns that reached SERVICE_REQUIRED before S
#      replacement              concerns where a replacement was suggested or required before S
#      concern_reopened         concerns REOPENED before S
#    why it can help: on its own a concern does not predict churn, but among customers who visit the return pages, those
#    with a concern churn about half as often (they are getting a product fixed, not leaving). The feature analysis in
#    churn_15d_checks shows this
# =============================================================================
SR_BLOCK = "service requests"
SR_FEATURES = ["concern_submitted", "concern_days_since_last", "concern_open_at_S", "service_required", "replacement",
               "concern_reopened"]
CONCERNS = "furlenco_silver.order_management_systems_evolve.product_concerns"
TRANSITIONS = "furlenco_silver.order_management_systems_evolve.state_transitions"
SR_STATES = ["UNDER_REVIEW", "SERVICE_REQUIRED", "REPLACEMENT_SUGGESTED", "REPLACEMENT_REQUIRED", "ADDRESSED", "REJECTED",
             "CANCELLED", "REOPENED"]

since = d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=7))
conc_sdf = (spark.table(CONCERNS)
            .filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("created_at") >= since))
            .select(F.col("id").alias("concern_id"), F.col("user_details_id").cast("bigint").alias("user_id"), "deleted_at")
            .join(cohort_sdf.select("user_id"), "user_id", "left_semi"))
sr_conc = conc_sdf.toPandas()
sr_states = (spark.table(TRANSITIONS)
             .filter((F.col("entity_type") == "PRODUCT_CONCERN") & (F.col("created_at") >= since)
                     & F.col("to_state").isin(SR_STATES))
             .select(F.col("entity_id").alias("concern_id"), "from_state", "to_state", F.col("created_at").alias("at"))
             .join(conc_sdf.select("concern_id"), "concern_id", "left_semi")
             .toPandas())

# ---- pandas from here: drop abandoned drafts, then one row per submitted concern with the day of each step ----
# abandoned drafts (SURVEY_RESPONSE_AWAITED -> CANCELLED) and deleted concerns are dropped AS OF EACH SCORING DAY (v10):
# from the day of that change / deletion, not over the whole history
draft_at = sr_states[(sr_states["from_state"] == "SURVEY_RESPONSE_AWAITED") & (sr_states["to_state"] == "CANCELLED")
                     ].groupby("concern_id")["at"].min()
n_draft_submitted = len(set(draft_at.index) & set(sr_states.loc[sr_states["to_state"] == "UNDER_REVIEW", "concern_id"]))
print(f"{len(draft_at):,} concerns went SURVEY_RESPONSE_AWAITED -> CANCELLED (abandoned drafts; {n_draft_submitted:,} submitted "
      f"afterwards); {int(sr_conc['deleted_at'].notna().sum()):,} concerns deleted; both dropped from the day it happened")
st = sr_states.merge(sr_conc, on="concern_id").merge(k[["user_id", "acquired"]], on="user_id")
st["day_n"] = ((ts(st["at"]) + IST).dt.normalize() - st["acquired"]).dt.days
st = st[st["day_n"].between(0, CHURN_DAYS) & (st["acquired"] + pd.to_timedelta(st["day_n"], unit="D") <= DATA_END)]
first = lambda states: st[st["to_state"].isin(states)].groupby("concern_id")["day_n"].min()
SR_CONCERNS = sr_conc.set_index("concern_id")[["user_id"]].assign(
    submitted=first(["UNDER_REVIEW"]), service=first(["SERVICE_REQUIRED"]),
    replacement=first(["REPLACEMENT_SUGGESTED", "REPLACEMENT_REQUIRED"]), reopened=first(["REOPENED"]),
    closed=st[st["to_state"].isin(["ADDRESSED", "REJECTED", "CANCELLED"])].groupby("concern_id")["day_n"].max())
SR_CONCERNS = SR_CONCERNS[SR_CONCERNS["submitted"].notna() & SR_CONCERNS["user_id"].isin(seen["user_id"])].reset_index()
acq_ = SR_CONCERNS["user_id"].map(k.set_index("user_id")["acquired"])
day_ = lambda s_: ((ts(s_) + IST).dt.normalize() - acq_).dt.days
SR_CONCERNS["draft_cancel_n"] = day_(SR_CONCERNS["concern_id"].map(draft_at))
SR_CONCERNS["deleted_n"] = day_(SR_CONCERNS["concern_id"].map(sr_conc.set_index("concern_id")["deleted_at"]))
SR_TRANSITIONS = st.loc[st["concern_id"].isin(SR_CONCERNS["concern_id"]), ["concern_id", "day_n", "at", "to_state"]]
SR_CLOSED = ["ADDRESSED", "REJECTED", "CANCELLED"]

def build_service_requests(keys):
    """Service-request features per (user_id, S) row of `keys`, using only concerns submitted before S."""
    cx = SR_CONCERNS.merge(keys, on="user_id")
    cx = cx[(cx["submitted"] < cx["S"]) & ~(cx["draft_cancel_n"] < cx["S"]) & ~(cx["deleted_n"] < cx["S"])].copy()
    tr_ = SR_TRANSITIONS.merge(cx[["concern_id", "S"]], on="concern_id")
    tr_ = tr_[tr_["day_n"] < tr_["S"]].sort_values("at")
    last_state = tr_.groupby(["concern_id", "S"])["to_state"].last()
    cx["open_at_S"] = ~pd.MultiIndex.from_frame(cx[["concern_id", "S"]]).map(last_state).isin(SR_CLOSED)
    g = lambda m: cx[m].groupby(["user_id", "S"]).size()
    out = pd.DataFrame({
        "concern_submitted": g(cx["submitted"] < cx["S"]),
        "concern_days_since_last": (cx["S"] - cx["submitted"]).groupby([cx["user_id"], cx["S"]]).min(),
        "concern_open_at_S": g(cx["open_at_S"]),
        "service_required": g(cx["service"] < cx["S"]),
        "replacement": g(cx["replacement"] < cx["S"]),
        "concern_reopened": g(cx["reopened"] < cx["S"])})
    out = out.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]]))
    out["concern_days_since_last"] = out["concern_days_since_last"].fillna(NEVER)
    return out.fillna(0).astype(int)[SR_FEATURES]

OPTIONAL_BLOCKS[SR_BLOCK] = {"features": SR_FEATURES, "build": build_service_requests}
n_users = SR_CONCERNS["user_id"].nunique()
print(f"service requests: {len(SR_CONCERNS):,} submitted concerns from {n_users:,} customers, days 0-{CHURN_DAYS}; "
      f"{int(SR_CONCERNS['service'].notna().sum()):,} reached SERVICE_REQUIRED, "
      f"{int(SR_CONCERNS['replacement'].notna().sum()):,} a replacement, {int(SR_CONCERNS['reopened'].notna().sum()):,} reopened")
print(f"block '{SR_BLOCK}' registered: {len(SR_FEATURES)} features -> {SR_FEATURES}")

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: DAYS SINCE JOINING   added 19-Nov-2026, version v7
#  TO DROP IT FROM THE MODEL: remove "days since joining" from CURRENT_BLOCKS in the Settings cell.
#
#    feature : days_since_joining = the scoring day S (SCORING_DAYS in Settings)
#    why     : every August joiner's lock-in ends about 91 days after joining (items.min_tenure_end_date; 99.6% between
#              day 80 and day 95), and customers ask to leave just before it ends. Churn in the next 15 days is 1.3% on
#              day 15 and 7.8% on day 75. The day is known when the model scores, so this is not future data
#    caveat  : it says WHEN a customer is at risk, not WHO. It cannot raise the within-day PR-AUC (model cell) on its own,
#              so judge every other block on that number
#    not used: items.tenure_start_date / tenure_end_date / tenure_in_months: they are rewritten at every renewal
#              (56,024 of 59,071 one-month August items no longer start at activation), so they would leak the future
# =============================================================================
TENURE_BLOCK, TENURE_FEATURES = "days since joining", ["days_since_joining"]

def build_days_since_joining(keys):
    """days_since_joining per (user_id, S) row of `keys`: the scoring day itself."""
    return keys.assign(days_since_joining=keys["S"]).set_index(["user_id", "S"])[TENURE_FEATURES].astype(int)

OPTIONAL_BLOCKS[TENURE_BLOCK] = {"features": TENURE_FEATURES, "build": build_days_since_joining}
print(f"block '{TENURE_BLOCK}' registered: {TENURE_FEATURES}")

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCKS: CHECKOUT FACTS and UPSELL ORDERS   added 19-Nov-2026 (v7), cancellation rules fixed 20-Nov-2026 (v7.1)
#  TO DROP ONE FROM THE MODEL: remove "checkout facts" or "upsell orders" from CURRENT_BLOCKS in the Settings cell.
#
#    source  : SMS orders (rental) of the August joiners, their items, and the day each order / item was CANCELLED
#              (state_transitions ORDER / ITEM -> CANCELLED). Orders keep the facts of the checkout; items.payment_details
#              and the delivery address are rewritten later, so they are not used
#    rule    : everything is "as of the scoring day S". An order or item counts on day S only if it was not cancelled
#              BEFORE S. Its state today is never used: it may have been cancelled after S, when it was still live
#    checkout facts (joining orders = orders placed on or before the joining day):
#      join_items             items in the joining orders, not cancelled before S
#      join_payable           amount payable at checkout (Rs, incl. tax) of the joining orders not cancelled before S
#      join_discount          discount given on those orders (Rs)
#      join_discount_share    discount / (payable + discount)
#      join_volume_cft        delivery volume of those orders
#      src_ios/android/mweb/web  platform of the first of those orders
#    upsell orders:
#      upsell_orders_before_S orders placed after the joining day and before S, and not cancelled before S
#                             (a cancelled upsell drops out from the day it was cancelled; most are cancelled the same day)
#    dropped 20-Nov: join_sfd (delivery slot chosen), join_early (early delivery), join_autopay_eligible: no churn signal
#              (churn 2.59% vs 2.83%, 2.76% vs 2.77%; delivery slot not chosen by only 0.5% of customers)
#    why     : see "Why the checkout facts and upsells are in the model" in churn_15d_history
# =============================================================================
ORDERS = "furlenco_silver.order_management_systems_evolve.orders"
TRANSITIONS = "furlenco_silver.order_management_systems_evolve.state_transitions"
CHECKOUT_BLOCK, UPSELL_BLOCK = "checkout facts", "upsell orders"
CHECKOUT_FEATURES = ["join_items", "join_payable", "join_discount", "join_discount_share", "join_volume_cft",
                     "src_ios", "src_android", "src_mweb", "src_web"]
UPSELL_FEATURES = ["upsell_orders_before_S"]

since = d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=92))
ord_sdf = (spark.table(ORDERS)
           .filter((F.col("vertical") == "FURLENCO_RENTAL") & (F.col("created_at") >= since))
           .join(cohort_sdf.select("user_id"), "user_id", "left_semi"))
cancelled = lambda entity: (spark.table(TRANSITIONS)
                            .filter((F.col("entity_type") == entity) & (F.col("to_state") == "CANCELLED")
                                    & (F.col("created_at") >= since))
                            .groupBy(F.col("entity_id").alias("id")).agg(F.min("created_at").alias("cancelled_at")))
orders = (ord_sdf.select(F.col("id").alias("order_id"), "user_id", "created_at", "source",
                         F.try_variant_get("payment_details_payable", "$.total", "string").cast("double").alias("payable_total"),
                         F.try_variant_get("payment_details_discounts", "$.total", "string").cast("double").alias("discount_total"),
                         F.col("logistics_attributes_snapshot_totalvolumeincft").cast("string").cast("double").alias("volume_cft"))
          .join(cancelled("ORDER").withColumnRenamed("id", "order_id"), "order_id", "left")
          .toPandas())
order_items = (spark.table(ITEMS).filter(F.col("vertical") == "FURLENCO_RENTAL")      # all items, whatever their state today
               .join(ord_sdf.select(F.col("id").alias("order_id")), "order_id", "left_semi")
               .select(F.col("id").alias("item_id"), "order_id")
               .join(cancelled("ITEM").withColumnRenamed("id", "item_id"), "item_id", "left")
               .toPandas())

# ---- pandas from here: days (IST) after joining for placing and cancelling ----
od = orders.merge(k[["user_id", "acquired"]], on="user_id")
day_after = lambda s_: ((ts(s_) + IST).dt.normalize() - od["acquired"]).dt.days
od["day_n"], od["cancel_n"] = day_after(od["created_at"]), day_after(od["cancelled_at"])
JOIN_ORDERS = od[od["day_n"] <= 0].copy()
oi = order_items.merge(JOIN_ORDERS[["order_id", "user_id", "acquired"]], on="order_id")
oi["cancel_n"] = ((ts(oi["cancelled_at"]) + IST).dt.normalize() - oi["acquired"]).dt.days
JOIN_ITEMS = oi[["user_id", "order_id", "cancel_n"]]
UPSELLS = od.loc[od["day_n"] > 0, ["user_id", "order_id", "day_n", "cancel_n"]]
live = lambda df, S_: ~(df["cancel_n"] < S_)                      # not cancelled before the scoring day
print(f"orders: {len(od):,} for {od['user_id'].nunique():,} customers; joining orders {len(JOIN_ORDERS):,} "
      f"({int((JOIN_ORDERS['cancel_n'] <= 0).sum()):,} cancelled by the joining day); joining items {len(JOIN_ITEMS):,}; "
      f"upsell orders {len(UPSELLS):,} ({int(UPSELLS['cancel_n'].notna().sum()):,} later cancelled)")

def build_checkout_facts(keys):
    """Checkout facts per (user_id, S): joining orders and items not cancelled before S."""
    jo = JOIN_ORDERS.merge(keys, on="user_id")
    jo = jo[live(jo, jo["S"])]
    out = jo.groupby(["user_id", "S"]).agg(join_payable=("payable_total", "sum"), join_discount=("discount_total", "sum"),
                                            join_volume_cft=("volume_cft", "sum"))
    ji = JOIN_ITEMS.merge(keys, on="user_id")
    ji = ji[live(ji, ji["S"])].merge(jo[["order_id", "S"]], on=["order_id", "S"])      # order live on the same S (v9)
    out["join_items"] = ji.groupby(["user_id", "S"]).size()
    first_src = jo.sort_values("created_at").drop_duplicates(["user_id", "S"]).set_index(["user_id", "S"])["source"]
    for src in ["IOS", "ANDROID", "MWEB", "WEB"]:
        out[f"src_{src.lower()}"] = (first_src.reindex(out.index) == src).astype(int)
    out["join_discount_share"] = out["join_discount"] / (out["join_payable"] + out["join_discount"]).replace(0, np.nan)
    out = out.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]]))
    return out.fillna(0).astype(float)[CHECKOUT_FEATURES]

def build_upsell_orders(keys):
    """Upsell orders placed after the joining day and before S, and not cancelled before S."""
    ux = UPSELLS.merge(keys, on="user_id")
    n = ux[(ux["day_n"] < ux["S"]) & live(ux, ux["S"])].groupby(["user_id", "S"]).size()
    return (n.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]])).fillna(0).astype(int)
            .rename("upsell_orders_before_S").to_frame())

OPTIONAL_BLOCKS[CHECKOUT_BLOCK] = {"features": CHECKOUT_FEATURES, "build": build_checkout_facts}
OPTIONAL_BLOCKS[UPSELL_BLOCK] = {"features": UPSELL_FEATURES, "build": build_upsell_orders}
print(f"block '{CHECKOUT_BLOCK}' registered: {CHECKOUT_FEATURES}")
print(f"block '{UPSELL_BLOCK}' registered: {UPSELL_FEATURES}")


# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: APP BEHAVIOUR   added 20-Nov-2026, version v8
#  TO DROP IT FROM THE MODEL: remove "app behaviour" from CURRENT_BLOCKS in the Settings cell.
#
#    source  : MoEngage events of the cohort (same table and IST-day rule as the app-events cell)
#    families and features (each: events on days 0..S-1, and days from the last one to S, 999 = never):
#      autopay_renewal   Autopay Pitch Denied, Autopay Pitch Opened, Renewal Summary autopay toggle,
#                        Renewal Success Page Opened, Renewal Payment Initiated
#      tenure_extension  Min Tenure Check Opened / Dismissed / Proceeded, Tenure changed on bulk tenure
#      shopping          Product Added to Cart, Variant tapped, Order Summary Loaded, Offers and Discounts Applied,
#                        Order Placed, SFD Selection Success Screen Loaded
#    why     : chosen from the event screen (EVENT SCREEN in churn_15d_checks) and kept because together they raised the 4-fold
#              within-day PR-AUC on top of v7.1 (gradient boosting 0.137 -> 0.151, 4 / 4 folds, no metric worse).
#              Tested and NOT added: product-issue pages, UNLMTD pages, app opens, app-review prompt, SMS Sent
#              (SMS follows the tenure calendar: pooled PR-AUC up, within-day not)
# =============================================================================
APP_BLOCK = "app behaviour"
APP_FAMILIES = {
    "autopay_renewal": ["Autopay Pitch Denied", "Autopay Pitch Opened", "Renewal Summary autopay toggle",
                        "Renewal Success Page Opened", "Renewal Payment Initiated"],
    "tenure_extension": ["Min Tenure Check Opened", "Min Tenure Check Dismissed", "Min Tenure Check Proceeded",
                         "Tenure changed on bulk tenure"],
    "shopping": ["Product Added to Cart", "Variant tapped", "Order Summary Loaded", "Offers and Discounts Applied",
                 "Order Placed", "SFD Selection Success Screen Loaded"]}
APP_FEATURES = [f"{fam}_{col}" for fam in APP_FAMILIES for col in ["events", "days_since_last"]]

APP_FAMILY_OF = {e_: fam for fam, evs in APP_FAMILIES.items() for e_ in evs}
app_daily = (spark.table(MOE_EVENTS)
             .select("moengage_user_id", "event", "event_timestamp", "export_day")
             .filter(F.col("event").isin(list(APP_FAMILY_OF))
                     & (F.col("export_day") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                     & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))))
             .join(moe_users, "moengage_user_id")
             .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
             .groupBy("user_id", "event", "day", "export_day").agg(F.count("*").alias("events"))
             .toPandas())

# ---- pandas from here: days 0-90 after joining, customers with a MoEngage id ----
ad = app_daily.assign(day=pd.to_datetime(app_daily["day"])).merge(k[["user_id", "acquired"]], on="user_id")
ad["day_n"] = (ad["day"] - ad["acquired"]).dt.days
ad["avail_n"] = (pd.to_datetime(ad["export_day"]) - ad["acquired"]).dt.days    # exported (available) day, v9
ad = ad[ad["day_n"].between(0, CHURN_DAYS) & (ad["day"] <= DATA_END) & ad["user_id"].isin(seen["user_id"])]
APP_DAILY = (ad.assign(family=ad["event"].map(APP_FAMILY_OF))
             .groupby(["user_id", "family", "day_n", "avail_n"], as_index=False)["events"].sum())
print(f"app behaviour: {len(APP_DAILY):,} customer-family-days; customers per family: "
      + ", ".join(f"{f_} {n:,}" for f_, n in APP_DAILY.groupby("family")["user_id"].nunique().items()))

def build_app_behaviour(keys):
    """Per (user_id, S): events of each family on days 0..S-1, and days from the last one to S (999 = never)."""
    x = APP_DAILY.merge(keys, on="user_id")
    x = x[(x["day_n"] < x["S"]) & (x["avail_n"] < x["S"])]
    g = x.groupby(["user_id", "S", "family"])
    out = pd.concat({"events": g["events"].sum(), "days_since_last": (x["S"] - x["day_n"]).groupby(
        [x["user_id"], x["S"], x["family"]]).min()}, axis=1).unstack("family")
    out.columns = [f"{fam}_{col}" for col, fam in out.columns]
    out = out.reindex(index=pd.MultiIndex.from_frame(keys[["user_id", "S"]]), columns=APP_FEATURES)
    for c_ in APP_FEATURES:
        out[c_] = out[c_].fillna(NEVER if c_.endswith("days_since_last") else 0)
    return out.astype(int)

OPTIONAL_BLOCKS[APP_BLOCK] = {"features": APP_FEATURES, "build": build_app_behaviour}
print(f"block '{APP_BLOCK}' registered: {APP_FEATURES}")

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: ACCOUNT ACTIONS   added 02-Dec-2026, version v14
#  TO DROP IT FROM THE MODEL: remove "account actions" from CURRENT_BLOCKS in the Settings cell.
#
#    source  : MoEngage events of the cohort (same table, IST-day and export-day rules as the app-behaviour cell)
#    families and features (each: events on days 0..S-1, and days from the last one to S, 999 = never):
#      renewal_commit   Renewal Tenure Selected, Products Selected for Renewal, Renewal Summary Page Opened
#      bundle_break     bundle_break_sheet_shown, bundle_break_confirmed, bundle_break_abandoned
#      buyout_pricing   TTO Product Selection Loaded, TTO Product Selected, TTO Offers and Discounts Page Opened,
#                       TTO Offers and Discounts Applied, TTO Proceed to Checkout
#      autopay_off      ACM End Mandate status screen loaded, Autopay Renewals KM bottom sheet - Switch to manual payments
#    why     : they separate customers who are in the return flow but are renewing, buying out or splitting a bundle (a partial
#              return, so no 15-day churn) from those who are really leaving (autopay switched off, no renewal activity).
#              Strict test 02-Dec-2026 (July + August joiners, data to 30-Nov, 12 folds, judged on precision of the riskiest 2%,
#              one cutoff): gradient boosting 31.6% -> 32.3% (11 / 12 folds), logistic regression 30.2% -> 31.3% (12 / 12),
#              PR-AUC 0.2005 -> 0.2073, out-of-time (train July, test August) 24.0% -> 25.3%.
#              Tested and NOT added on their own (no gain): FAQ / dispute pages, renewal offers, refunds list, autopay pitch
#              accepted, plan merge (CTD), care add-on (VAS) pages
# =============================================================================
ACC_BLOCK = "account actions"
ACC_FAMILIES = {
    "renewal_commit": ["Renewal Tenure Selected", "Products Selected for Renewal", "Renewal Summary Page Opened"],
    "bundle_break": ["bundle_break_sheet_shown", "bundle_break_confirmed", "bundle_break_abandoned"],
    "buyout_pricing": ["TTO Product Selection Loaded", "TTO Product Selected", "TTO Offers and Discounts Page Opened",
                       "TTO Offers and Discounts Applied", "TTO Proceed to Checkout"],
    "autopay_off": ["ACM End Mandate status screen loaded", "Autopay Renewals KM bottom sheet - Switch to manual payments"]}
ACC_FEATURES = [f"{fam}_{col}" for fam in ACC_FAMILIES for col in ["events", "days_since_last"]]

ACC_FAMILY_OF = {e_: fam for fam, evs in ACC_FAMILIES.items() for e_ in evs}
acc_daily = (spark.table(MOE_EVENTS)
             .select("moengage_user_id", "event", "event_timestamp", "export_day")
             .filter(F.col("event").isin(list(ACC_FAMILY_OF))
                     & (F.col("export_day") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                     & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))))
             .join(moe_users, "moengage_user_id")
             .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
             .groupBy("user_id", "event", "day", "export_day").agg(F.count("*").alias("events"))
             .toPandas())

# ---- pandas from here: days 0-90 after joining, customers with a MoEngage id ----
acd = acc_daily.assign(day=pd.to_datetime(acc_daily["day"])).merge(k[["user_id", "acquired"]], on="user_id")
acd["day_n"] = (acd["day"] - acd["acquired"]).dt.days
acd["avail_n"] = (pd.to_datetime(acd["export_day"]) - acd["acquired"]).dt.days
acd = acd[acd["day_n"].between(0, CHURN_DAYS) & (acd["day"] <= DATA_END) & acd["user_id"].isin(seen["user_id"])]
ACC_DAILY = (acd.assign(family=acd["event"].map(ACC_FAMILY_OF))
             .groupby(["user_id", "family", "day_n", "avail_n"], as_index=False)["events"].sum())
print(f"account actions: {len(ACC_DAILY):,} customer-family-days; customers per family: "
      + ", ".join(f"{f_} {n:,}" for f_, n in ACC_DAILY.groupby("family")["user_id"].nunique().items()))

def build_account_actions(keys):
    """Per (user_id, S): events of each family on days 0..S-1 (exported before S), and days from the last one to S (999 = never)."""
    x = ACC_DAILY.merge(keys, on="user_id")
    x = x[(x["day_n"] < x["S"]) & (x["avail_n"] < x["S"])]
    g = x.groupby(["user_id", "S", "family"])
    out = pd.concat({"events": g["events"].sum(), "days_since_last": (x["S"] - x["day_n"]).groupby(
        [x["user_id"], x["S"], x["family"]]).min()}, axis=1).unstack("family")
    out.columns = [f"{fam}_{col}" for col, fam in out.columns]
    out = out.reindex(index=pd.MultiIndex.from_frame(keys[["user_id", "S"]]), columns=ACC_FEATURES)
    for c_ in ACC_FEATURES:
        out[c_] = out[c_].fillna(NEVER if c_.endswith("days_since_last") else 0)
    return out.astype(int)

OPTIONAL_BLOCKS[ACC_BLOCK] = {"features": ACC_FEATURES, "build": build_account_actions}
print(f"block '{ACC_BLOCK}' registered: {ACC_FEATURES}")


# COMMAND ----------

# =============================================================================
#  ELIGIBILITY AS OF THE SCORING DAY (v9, rebuilt in v10): who gets a row on day S (run the setup cell first)
#    held item  : a rental item delivered or activated before S, and NOT out of the customer's hands on day S. An item is out
#                 when its last exit-related state change before S is an exit: PICKED_UP, SWAPPED, PURCHASED (rent-to-purchase),
#                 RELOCATED or CANCELLED (state_transitions, ITEM). A later change back (e.g. PICKED_UP -> PICKUP_TO_BE_SCHEDULED)
#                 brings it back
#    covered    : the item has a return request PLACED before S (its first RETURN_ITEM -> PENDING change; created_at is not
#                 used, 51 return items were created already cancelled and never placed) and not cancelled before S
#    eligible   : at least one held item that is not covered
#  Also used by the feature table: unresolved_full_request() flags a 0 label whose customer had asked to return everything
#  inside the window and whose request is still pending today (neither completed nor cancelled), so the 0 is not final.
# =============================================================================
RETURN_ITEMS = "furlenco_silver.order_management_systems_evolve.return_items"
TRANSITIONS = "furlenco_silver.order_management_systems_evolve.state_transitions"
EXIT_STATES = ["PICKED_UP", "SWAPPED", "PURCHASED", "RELOCATED", "CANCELLED"]
since_ = d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=31))
it_sdf = (spark.table(ITEMS).filter(F.col("vertical") == "FURLENCO_RENTAL")
          .join(cohort_sdf.select("user_id"), "user_id", "left_semi")
          .select(F.col("id").alias("item_id"), "user_id", F.least("delivery_date", "activation_date").alias("started"))
          .filter(F.col("started").isNotNull()))
held_items = it_sdf.toPandas()
item_exits = (spark.table(TRANSITIONS)
              .filter((F.col("entity_type") == "ITEM") & (F.col("created_at") >= since_)
                      & (F.col("to_state").isin(EXIT_STATES) | F.col("from_state").isin(EXIT_STATES)))
              .join(it_sdf.select(F.col("item_id").alias("entity_id")), "entity_id", "left_semi")
              .select(F.col("entity_id").alias("item_id"), "to_state", F.col("created_at").alias("at"))
              .toPandas())
ri_sdf = (spark.table(RETURN_ITEMS).join(it_sdf.select("item_id"), "item_id", "left_semi")
          .select(F.col("id").alias("return_item_id"), "item_id"))
first_at = lambda state: F.min(F.when(F.col("to_state") == state, F.col("created_at")))
ri_dates = (spark.table(TRANSITIONS)
            .filter((F.col("entity_type") == "RETURN_ITEM") & (F.col("created_at") >= since_)
                    & F.col("to_state").isin("PENDING", "CANCELLED", "COMPLETED"))
            .join(ri_sdf.select(F.col("return_item_id").alias("entity_id")), "entity_id", "left_semi")
            .groupBy(F.col("entity_id").alias("return_item_id"))
            .agg(first_at("PENDING").alias("placed_at"), first_at("CANCELLED").alias("cancelled_at"),
                 first_at("COMPLETED").alias("completed_at")))
item_returns = ri_sdf.join(ri_dates, "return_item_id", "left").toPandas()

# ---- pandas from here: days (IST) after joining ----
acq_of = k.set_index("user_id")["acquired"]
HELD = held_items.assign(acquired=lambda t: t["user_id"].map(acq_of)).dropna(subset=["acquired"])
HELD["start_n"] = (pd.to_datetime(HELD["started"]) - HELD["acquired"]).dt.days
day_of = lambda s_, acq: ((ts(s_) + IST).dt.normalize() - acq).dt.days
EXITS = item_exits.merge(HELD[["item_id", "acquired"]], on="item_id")
EXITS["day_n"], EXITS["is_exit"] = day_of(EXITS["at"], EXITS["acquired"]), EXITS["to_state"].isin(EXIT_STATES)
RQ = item_returns.merge(HELD[["item_id", "user_id", "acquired"]], on="item_id")
for col in ["placed", "cancelled", "completed"]:
    RQ[f"{col}_n"] = day_of(RQ[f"{col}_at"], RQ["acquired"])
RQ = RQ[RQ["placed_n"].notna()]                                              # never placed = not a request


def eligible(keys):
    """True per (user_id, S) row of `keys` when the customer still holds, on day S, an item delivered before S that has not
    left (exit state) and is not covered by a return request placed before S and not cancelled before S."""
    ks = keys[["user_id", "S"]].drop_duplicates()
    h = HELD[["user_id", "item_id", "start_n"]].merge(ks, on="user_id")
    h = h[h["start_n"] < h["S"]]
    ex = EXITS.merge(h[["item_id", "S"]], on="item_id")
    ex = ex[ex["day_n"] < ex["S"]].sort_values("at")
    gone = ex.groupby(["item_id", "S"])["is_exit"].last()
    gone = gone[gone].index
    h = h[~pd.MultiIndex.from_frame(h[["item_id", "S"]]).isin(gone)]
    r = RQ.merge(ks, on="user_id")
    r = r[(r["placed_n"] < r["S"]) & ~(r["cancelled_n"] < r["S"])]
    covered = pd.MultiIndex.from_frame(r[["item_id", "S"]].drop_duplicates())
    free = h[~pd.MultiIndex.from_frame(h[["item_id", "S"]]).isin(covered)].groupby(["user_id", "S"]).size()
    return pd.Series(pd.MultiIndex.from_frame(keys[["user_id", "S"]]).isin(free.index), index=keys.index)


def unresolved_full_request(rows):
    """For rows (user_id, S, window_end): True when, right after the window, the customer holds nothing free (asked to return
    everything) and a request placed inside the window is still pending today (not completed, not cancelled)."""
    after = rows[["user_id"]].assign(S=rows["window_end"].to_numpy() + 1)
    nothing_left = ~eligible(after).to_numpy()
    r = RQ.merge(rows[["user_id", "S", "window_end"]], on="user_id")
    pend = r[r["placed_n"].between(r["S"], r["window_end"]) & r["cancelled_n"].isna() & r["completed_n"].isna()]
    has_pending = pd.MultiIndex.from_frame(rows[["user_id", "S"]]).isin(pd.MultiIndex.from_frame(pend[["user_id", "S"]]))
    return pd.Series(nothing_left & has_pending, index=rows.index)


print(f"eligibility data: {HELD['item_id'].nunique():,} items of {HELD['user_id'].nunique():,} customers; "
      f"{int(EXITS['is_exit'].sum()):,} item exits ({EXITS.loc[EXITS['is_exit'], 'to_state'].value_counts().to_dict()}); "
      f"{len(RQ):,} placed return requests ({int(RQ['cancelled_n'].notna().sum()):,} later cancelled, "
      f"{int((RQ['cancelled_n'].isna() & RQ['completed_n'].isna()).sum()):,} still pending)")

# COMMAND ----------

# =============================================================================
#  FEATURE TABLE: one row per customer per scoring day S in SCORING_DAYS (Settings; run the two cells above first)
#    eligible : MoEngage id, and on day S still holds an item not covered by an open return request (eligibility cell, v9)
#    label    : churn_next15 = the churning request (behind the first FULL pickup) falls on days S..S+14: 15 days on every
#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days)
#    features : only events on days 0..S-1 (before the scoring day); timing = days back from S, never from the request
#    label_final : the window ended at least LABEL_BUFFER_DAYS before DATA_END (v9). A request only becomes visible once its
#               FULL pickup is done (median 6 days later, 99% within 24), so a younger label could still flip from 0 to 1
#    availability: app events count only if exported before S (avail_n < S)
#  Cost: events x 5 scoring days, about 2-3M rows in pandas.
# =============================================================================
S_DAYS = list(SCORING_DAYS)
NEVER = 999                                   # days_since_* when the family was never used before S
# WINDOW (15 days) and LABEL_BUFFER_DAYS (30 days) come from the Settings cell
REC_BINS, REC_LABELS = [0, 7, 14, 30, NEVER - 1, np.inf], ["1-7", "8-14", "15-30", "31+", "never"]

# ---- 1. the grid: eligible (customer, S) rows and their label ----
grid = (seen[["user_id", "acquired", "outcome", "decision_day_n", "pickup_day_n"]]
        .merge(pd.DataFrame({"S": S_DAYS}), how="cross"))
grid["window_end"] = grid["S"] + WINDOW - 1                                  # days S..S+14 on every scoring day (v9)
old_rule = (grid["outcome"] != OUTCOMES[0]) | (grid["decision_day_n"] >= grid["S"])      # pre-v9 rule, for comparison only
grid["eligible"] = eligible(grid[["user_id", "S"]])
print(f"eligible rows: {int(grid['eligible'].sum()):,} (pre-v9 rule: {int(old_rule.sum()):,}); eligible rows whose churning "
      f"request came before S: {int((grid['eligible'] & ~old_rule).sum()):,}")
grid = grid[grid["eligible"]].drop(columns="eligible").copy()
grid["churn_next15"] = (grid["decision_day_n"].between(grid["S"], grid["window_end"])).astype(int)
grid["label_final"] = (grid["acquired"] + pd.to_timedelta(grid["window_end"] + LABEL_BUFFER_DAYS, unit="D")) <= DATA_END

# label check (v10): how often would a label that was already final FLIP_CHECK_DAYS ago have changed since?
FLIP_CHECK_DAYS = 14
then = DATA_END - pd.Timedelta(days=FLIP_CHECK_DAYS)
was_final = (grid["acquired"] + pd.to_timedelta(grid["window_end"] + LABEL_BUFFER_DAYS, unit="D")) <= then
label_then = (grid["decision_day_n"].between(grid["S"], grid["window_end"])
              & (grid["acquired"] + pd.to_timedelta(grid["pickup_day_n"], unit="D") <= then)).astype(int)
flips = was_final & (label_then != grid["churn_next15"])
print(f"label check: {int(was_final.sum()):,} rows were already final {FLIP_CHECK_DAYS} days ago; {int(flips.sum()):,} of their "
      f"labels have changed since ({100 * flips.sum() / max(was_final.sum(), 1):.2f}%)")
# unresolved full returns (v10): a final 0 whose customer asked to return everything in the window and is still pending
grid["unresolved"] = False
fin0 = grid["label_final"] & (grid["churn_next15"] == 0)
grid.loc[fin0, "unresolved"] = unresolved_full_request(grid.loc[fin0, ["user_id", "S", "window_end"]]).to_numpy()
print(f"unresolved: {int(grid['unresolved'].sum()):,} final rows labelled 0 have a still-pending request to return everything "
      f"in their window; they are not final until it resolves")
grid["label_final"] = grid["label_final"] & ~grid["unresolved"]

# ---- 2. events before S, per row and family ----
x = ev.merge(grid[["user_id", "S"]], on="user_id")
x = x[(x["day_n"] < x["S"]) & (x["avail_n"] < x["S"])].copy()        # happened AND exported before S
assert (x["day_n"] < x["S"]).all()                                          # leakage guard: nothing on/after S
x["ago"] = x["S"] - x["day_n"]                                              # 1 = the day before S
x["e7"] = x["events"].where(x["ago"] <= 7, 0)
x["e14"] = x["events"].where(x["ago"] <= 14, 0)
x["e30"] = x["events"].where(x["ago"] <= 30, 0)
f = (x.groupby(["user_id", "S", "family"])
     .agg(events=("events", "sum"), events_last7=("e7", "sum"),
          events_last14=("e14", "sum"), events_last30=("e30", "sum"), days_since_last=("ago", "min"))
     .unstack("family"))
f.columns = [f"{SLUG[fam]}_{col}" for col, fam in f.columns]

# ---- 2b. return depth: deepest return step before S, and days since it was last reached ----
sx = steps.merge(grid[["user_id", "S"]], on="user_id")
sx = sx[(sx["day_n"] < sx["S"]) & (sx["avail_n"] < sx["S"])].copy()
sub_s = SUBMITS.merge(grid[["user_id", "S"]], on="user_id")                 # submissions known (exported) before S (v10)
sub_s = sub_s[(sub_s["day_n"] < sub_s["S"]) & (sub_s["avail_n"] < sub_s["S"])][["user_id", "S", "day_n"]].drop_duplicates()
sx = sx.merge(sub_s.assign(submitted=True), on=["user_id", "S", "day_n"], how="left")
sx = sx[sx["submitted"].isna()].drop(columns="submitted")
assert (sx["day_n"] < sx["S"]).all()                                        # leakage guard: nothing on/after S
sx["ago"] = sx["S"] - sx["day_n"]
deep = sx.groupby(["user_id", "S"])["step"].max().rename("return_deepest_step")
sx = sx.join(deep, on=["user_id", "S"])
deep_ago = (sx[sx["step"] == sx["return_deepest_step"]].groupby(["user_id", "S"])["ago"].min()
            .rename("return_days_since_deepest"))

# ---- 3. assemble ----
table = grid.join(f, on=["user_id", "S"]).join(deep, on=["user_id", "S"]).join(deep_ago, on=["user_id", "S"])
table["return_deepest_step"] = table["return_deepest_step"].fillna(0).astype(int)
table["return_days_since_deepest"] = table["return_days_since_deepest"].fillna(NEVER).astype(int)
table["return_deepest_step_name"] = table["return_deepest_step"].map(STEP_NAME)

# ---- 2c. feature blocks: every block cell above registered its build function in OPTIONAL_BLOCKS ----
OPTIONAL_FEATURES = {}
for block, spec in OPTIONAL_BLOCKS.items():
    feats = spec["build"](grid[["user_id", "S"]])
    assert feats.index.is_unique and len(feats) == len(grid), f"block {block}: one row per (customer, scoring day) expected"
    table = table.join(feats[spec["features"]], on=["user_id", "S"])
    OPTIONAL_FEATURES[block] = spec["features"]
ALL_OPTIONAL = [c_ for cols in OPTIONAL_FEATURES.values() for c_ in cols]
for fam in FAMS:
    s = SLUG[fam]
    for col in ["events", "events_last7", "events_last14", "events_last30"]:
        c_ = f"{s}_{col}"
        table[c_] = table[c_].fillna(0).astype(int) if c_ in table else 0
    for col in ["days_since_last"]:
        c_ = f"{s}_{col}"
        table[c_] = table[c_].fillna(NEVER).astype(int) if c_ in table else NEVER
    table[f"{s}_used"] = (table[f"{s}_events"] > 0).astype(int)
    table[f"{s}_recency_bucket"] = pd.cut(table[f"{s}_days_since_last"], REC_BINS, labels=REC_LABELS).astype(str)
table = table.rename(columns={"S": "scoring_day"})
table["scoring_date"] = table["acquired"] + pd.to_timedelta(table["scoring_day"], unit="D")
ID_COLS = ["user_id", "acquired", "scoring_day", "scoring_date", "label_final", "churn_next15", "window_end",
           "decision_day_n", "pickup_day_n", "unresolved"]     # last four: label bookkeeping, not model inputs
# model features: one count and one timing column per family, no overlapping columns.
#   dropped (correlated with the kept ones): *_used (= events > 0), *_events_last7/14/30 (subsets of events)
#   they stay in FEATURE_TABLE for reading, but are not fed to the model
FEATURES = [f"{SLUG[fam]}_{col}" for fam in FAMS for col in ["events", "days_since_last"]]
DEPTH_FEATURES = ["return_deepest_step", "return_days_since_deepest"]                 # return depth (model features)
EXTRA_COLS = [f"{SLUG[fam]}_{col}" for fam in FAMS for col in ["used", "events_last7", "events_last14", "events_last30"]]
BUCKETS_COLS = [f"{SLUG[fam]}_recency_bucket" for fam in FAMS]          # for reading only, not fed to the model
FEATURE_TABLE = table[ID_COLS + FEATURES + DEPTH_FEATURES + ALL_OPTIONAL + EXTRA_COLS + BUCKETS_COLS + ["return_deepest_step_name"]].sort_values(["user_id", "scoring_day"]).reset_index(drop=True)

# ---- 4. summary ----
lab = FEATURE_TABLE[FEATURE_TABLE["label_final"]]
SUMMARY_S = (FEATURE_TABLE.groupby("scoring_day")
             .agg(rows=("user_id", "size"), label_final_rows=("label_final", "sum"))
             .join(lab.groupby("scoring_day").agg(churn_next15=("churn_next15", "sum"),
                                                  churn_rate_pct=("churn_next15", "mean"))))
SUMMARY_S["churn_rate_pct"] = (100 * SUMMARY_S["churn_rate_pct"]).round(2)
print(f"optional blocks in use: {', '.join(OPTIONAL_FEATURES) or 'none'}")
print(f"FEATURE_TABLE: {len(FEATURE_TABLE):,} rows x {len(FEATURES) + len(DEPTH_FEATURES) + len(ALL_OPTIONAL)} model features, {FEATURE_TABLE['user_id'].nunique():,} customers; "
      f"{int(FEATURE_TABLE['label_final'].sum()):,} rows have a final label")
print(SUMMARY_S.to_string())
print(f"churners counted across all windows: {int(FEATURE_TABLE['churn_next15'].sum()):,} "
      f"(should be about the {int((seen['outcome'] == OUTCOMES[0]).sum()):,} churners with a MoEngage id, minus those who decided on days 0-14)")


# COMMAND ----------

# =============================================================================
#  MODEL HELPERS (used by the sanity checks, the results and churn_15d_checks)
#    prep        : "days since" capped at 120, everything log-scaled (log(1 + x))
#    top_k       : flag the riskiest frac of rows (one cutoff over all scoring days): precision, recall, lift, accuracy
#    within_day  : PR-AUC inside each scoring day, averaged (the calendar cannot raise it)
#    scores      : every tracked metric for one set of scores
# =============================================================================
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42
def prep(df, cols):
    """Cap 'never' (999) at 120 days and log-scale counts, so the linear model is not dominated by large values."""
    X = df[cols].astype(float).copy()
    days = [c for c in cols if "days_since" in c]
    X[days] = X[days].clip(upper=120)
    return np.log1p(X)


def top_k(score, truth, frac, seed=SEED):
    """Flag the top `frac` of rows by score (random tie-break) as churners: precision, recall, lift and accuracy."""
    order = np.lexsort((np.random.default_rng(seed).random(len(score)), -score))
    n = max(1, int(round(frac * len(score))))
    hit = truth[order[:n]].sum()
    prec = hit / n
    true_neg = (len(truth) - n) - (truth.sum() - hit)
    return prec, hit / max(truth.sum(), 1), prec / truth.mean(), (hit + true_neg) / len(truth)


def within_day(score, truth, day):
    # PR-AUC inside each scoring day, averaged over the days (the calendar cannot help here)
    return np.mean([average_precision_score(truth[day == s_], score[day == s_])
                    for s_ in np.unique(day) if truth[day == s_].any()])


MODELS = {"logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=10)),
          "gradient boosting": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                                                      min_samples_leaf=50, l2_regularization=1.0,
                                                                      random_state=SEED)}


METRICS = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 5% accuracy %",
           "top 10% precision %", "top 10% recall %", "top 10% accuracy %",
           "top 1% precision %", "top 1% recall %", "top 2% precision %", "top 2% recall %"]   # 1% / 2%: v14 (precision focus)


def scores(p, yt, days):
    """Every tracked metric for scores p on labels yt (days = scoring day of each row)."""
    out = {"PR-AUC": average_precision_score(yt, p), "within-day PR-AUC": within_day(p, yt, days), "ROC-AUC": roc_auc_score(yt, p)}
    for frac in (0.01, 0.02, 0.05, 0.10):
        prec, rec, _, acc = top_k(p, yt, frac)
        out |= {f"top {frac:.0%} precision %": 100 * prec, f"top {frac:.0%} recall %": 100 * rec,
                f"top {frac:.0%} accuracy %": 100 * acc}
    return out

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Sanity checks
# MAGIC Thirteen automatic checks of what the cells above produced, so you can trust the numbers without reading the code.
# MAGIC **All should be PASS.** A FAIL means something in the data or the code broke, and the run is then **not** logged to MLflow.
# MAGIC A WARN is worth a look but does not stop the run. Each logged run also stores this table (`sanity_checks.csv` in MLflow).

# COMMAND ----------

# =============================================================================
#  3. SANITY CHECKS: PASS / WARN / FAIL (a FAIL stops this run from being logged to MLflow)
#    1  future data    "days since" values are never below 1 (an event ON the scoring day would give 0, a later one less)
#    2  recount        return-flow events of 500 random rows, recounted straight from the raw app events, match the table
#    3  values         no missing or negative feature values
#    4  window         the label window is S .. S+14 on every row
#    5  label          churn_next15 = 1 exactly when the churning request falls inside the window
#    6  label wait     every final label waited LABEL_BUFFER_DAYS after its window ended
#    7  one row        one row per customer per scoring day
#    8  folds          no customer is in both the training and the test part of a fold
#    9  no give-away   no single feature predicts the label almost perfectly (ROC-AUC 0.90+ would mean it leaks the answer)
#    10 noise test     the model trained on SHUFFLED labels scores like random (if not, the scoring itself leaks)
#    11 stable labels  labels already final 14 days ago have (almost) not changed since                (warning only)
#    12 churn rates    churn per scoring day between 0.5% and 15%                                      (warning only)
#    13 row count      final rows did not drop by more than 5% against the last logged run              (warning only)
# =============================================================================
checks = []


def check(name, ok, detail, warn_only=False):
    checks.append({"check": name, "result": "PASS" if ok else ("WARN" if warn_only else "FAIL"), "detail": detail})


model_cols = FEATURES + DEPTH_FEATURES + ALL_OPTIONAL
fin = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)
y_fin, fold_fin = fin["churn_next15"].to_numpy(), (fin["user_id"] % 4).to_numpy()

days_cols = [c_ for c_ in model_cols if "days_since" in c_]
n_low = int((FEATURE_TABLE[days_cols] < 1).sum().sum())
check("1 No feature uses the scoring day or later", n_low == 0, f"'days since' values below 1: {n_low} (in {len(days_cols)} columns)")

smp = FEATURE_TABLE.sample(min(500, len(FEATURE_TABLE)), random_state=SEED)[["user_id", "scoring_day", "return_flow_events"]]
raw = ev[ev["family"] == "return flow"].merge(smp[["user_id", "scoring_day"]], on="user_id")
raw = raw[(raw["day_n"] < raw["scoring_day"]) & (raw["avail_n"] < raw["scoring_day"])]
recount = raw.groupby(["user_id", "scoring_day"])["events"].sum()
in_table = smp.set_index(["user_id", "scoring_day"])["return_flow_events"]
n_diff = int((recount.reindex(in_table.index).fillna(0) != in_table).sum())
check("2 Recount from the raw app events matches", n_diff == 0, f"return-flow events of {len(smp)} random rows: {n_diff} differ")

n_na, n_neg = int(FEATURE_TABLE[model_cols].isna().sum().sum()), int((FEATURE_TABLE[model_cols] < 0).sum().sum())
check("3 No missing or negative feature values", n_na == 0 and n_neg == 0, f"missing {n_na}, negative {n_neg} ({len(model_cols)} columns)")

ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == WINDOW - 1).all())
check(f"4 Label window is {WINDOW} days on every row", ok_window, f"window = scoring day .. scoring day + {WINDOW - 1}")

expected = fin["decision_day_n"].between(fin["scoring_day"], fin["window_end"]).astype(int).to_numpy()
check("5 Label = churning request inside the window", bool((y_fin == expected).all()), f"rows that disagree: {int((y_fin != expected).sum())}")

too_young = int((fin["acquired"] + pd.to_timedelta(fin["window_end"] + LABEL_BUFFER_DAYS, unit="D") > DATA_END).sum())
check(f"6 Final labels waited {LABEL_BUFFER_DAYS} days after their window", too_young == 0, f"final rows too young: {too_young}")

n_dup = int(FEATURE_TABLE.duplicated(["user_id", "scoring_day"]).sum())
check("7 One row per customer per scoring day", n_dup == 0, f"duplicate rows: {n_dup}")

n_both = sum(len(set(fin.loc[fold_fin == f_, "user_id"]) & set(fin.loc[fold_fin != f_, "user_id"])) for f_ in range(4))
check("8 Training and test customers never overlap", n_both == 0, f"customers in both parts of a fold: {n_both} (folds = user_id % 4)")

auc_one = {c_: roc_auc_score(y_fin, fin[c_]) for c_ in model_cols if fin[c_].nunique() > 1}
strongest = max(auc_one, key=lambda c_: abs(auc_one[c_] - 0.5))
auc_top = max(auc_one[strongest], 1 - auc_one[strongest])
check("9 No single feature gives the answer away", auc_top < 0.90, f"strongest single feature: {strongest}, ROC-AUC {auc_top:.3f}")

y_shuffled = np.random.default_rng(SEED).permutation(y_fin)
X_check, test_ = prep(fin, model_cols), fold_fin == 0
p_check = MODELS["logistic regression"]().fit(X_check[~test_], y_shuffled[~test_]).predict_proba(X_check[test_])[:, 1]
pr_shuffled, pr_random = average_precision_score(y_shuffled[test_], p_check), y_shuffled[test_].mean()
check("10 Shuffled labels score like random", pr_shuffled < 2 * pr_random,
      f"PR-AUC on shuffled labels {pr_shuffled:.3f}, random {pr_random:.3f} (real labels: see the results)")

check("11 Final labels are stable", int(flips.sum()) <= 0.005 * max(int(was_final.sum()), 1),
      f"{int(flips.sum())} of {int(was_final.sum()):,} labels final {FLIP_CHECK_DAYS} days ago have changed since", warn_only=True)

rates = fin.groupby("scoring_day")["churn_next15"].mean()
check("12 Churn rate per scoring day is plausible", bool(rates.between(0.005, 0.15).all()),
      ", ".join(f"day {int(s_)}: {100 * r_:.2f}%" for s_, r_ in rates.items()), warn_only=True)

last_rows = None
try:
    import mlflow
    logged = mlflow.search_runs(experiment_names=[MLFLOW_EXPERIMENT], order_by=["attributes.start_time DESC"], max_results=100)
    if "params.final_rows" in logged:
        same_cohort = logged[logged.get("tags.cohort", pd.Series(COHORT_TAG, index=logged.index)) == COHORT_TAG]
        rows_ = same_cohort["params.final_rows"].dropna()
        last_rows = int(float(rows_.iloc[0])) if len(rows_) else None
except Exception as err:
    print(f"(row-count check: MLflow not readable, {type(err).__name__})")
check("13 Final rows did not drop against the last logged run", last_rows is None or len(fin) >= 0.95 * last_rows,
      f"now {len(fin):,}, last logged run {last_rows:,}" if last_rows else "no earlier logged run of this cohort", warn_only=True)

SANITY = pd.DataFrame(checks)
SANITY_OK = not (SANITY["result"] == "FAIL").any()
display(SANITY)
n_warn = int((SANITY["result"] == "WARN").sum())
if not SANITY_OK:
    print("FAIL: " + "; ".join(SANITY.loc[SANITY["result"] == "FAIL", "check"]) + ". This run will NOT be logged to MLflow.")
else:
    print("ALL 13 CHECKS PASS" if n_warn == 0 else f"no FAIL; {n_warn} warning(s): see the WARN rows (the run is still logged)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Out-of-time test
# MAGIC Coverage (final rows per joining month and scoring day), the comparison per scoring day, then all metrics pooled over the test's
# MAGIC scoring days (in-time rows resampled to the test's mix of days), benchmarks, calibration and call-list sizes. The MLflow cell logs
# MAGIC the pooled test metrics; the chart shows each scoring day.

# COMMAND ----------

# =============================================================================
#  4. OUT-OF-TIME TEST: train on TRAIN_MONTHS joiners, test on TEST_MONTHS joiners on TEST_SCORING_DAYS (final rows only)
#    model      : the current features (CURRENT_BLOCKS) and model settings (MODELS), exactly as churn_15d_model
#    training   : ALL final rows of the training months (every scoring day 14-84, as the live model)
#    in-time    : 4-fold out-of-fold scores of the training months (what churn_15d_model reports), on the same scoring days
#    test       : the SAME 4 fold models score the test months' final rows on TEST_SCORING_DAYS (a test customer goes to the
#                 model of its user_id % 4 group), so in-time and test numbers come from identical models, trained on the
#                 same rows, with the same features, settings, eligibility, label rule and scoring days
#    day mix    : pooled in-time rows are sampled WITHOUT replacement to the test's exact share of each scoring day
#    best model : chosen on the training months only (in-time PR-AUC), never on the test
#    metrics    : the 13 metrics of churn_15d_model (riskiest 1 / 2 / 5 / 10% = one cutoff over all test rows)
#    90% interval: N_BOOT bootstrap resamples of test customers; "holds" = the in-time value is inside the interval
# =============================================================================
rng_ = np.random.default_rng(SEED)
fin = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)
month = fin["acquired"].dt.strftime("%Y-%m").to_numpy()
sd_oot = fin["scoring_day"].to_numpy()
on_days = np.isin(sd_oot, TEST_SCORING_DAYS)
tr = np.isin(month, TRAIN_MONTHS)
te = np.isin(month, TEST_MONTHS) & on_days
COLS_OOT = FEATURES + DEPTH_FEATURES + [c_ for b in CURRENT_BLOCKS for c_ in OPTIONAL_FEATURES[b]]
X_oot = prep(fin, COLS_OOT); y_oot = fin["churn_next15"].to_numpy(); uid_oot = fin["user_id"].to_numpy()

COVERAGE = (fin.assign(month=month).groupby(["month", "scoring_day"])["churn_next15"].agg(rows="size", churners="sum")
            .unstack("scoring_day").fillna(0).astype(int))
print(f"data to {DATA_END:%d-%b-%Y}. Final rows per joining month (rows / churners) and scoring day; "
      f"test uses {', '.join(TEST_MONTHS)} on days {TEST_SCORING_DAYS}:")
print(COVERAGE["rows"].astype(str).add(" / ").add(COVERAGE["churners"].astype(str)).to_string())
assert tr.any() and te.any(), "no final rows in the training or test months yet"

fold_oot = uid_oot % 4
OOF_IN = {m_name: np.full(len(y_oot), np.nan) for m_name in MODELS}
P_ALL = {m_name: np.full(len(y_oot), np.nan) for m_name in MODELS}
for m_name, make in MODELS.items():
    for f_ in range(4):
        model_ = make().fit(X_oot[tr & (fold_oot != f_)], y_oot[tr & (fold_oot != f_)])   # trained on 3 of 4 training groups
        b_, c_ = tr & (fold_oot == f_), te & (fold_oot == f_)
        OOF_IN[m_name][b_] = model_.predict_proba(X_oot[b_])[:, 1]                         # in-time: the held-out training group
        P_ALL[m_name][c_] = model_.predict_proba(X_oot[c_])[:, 1]                          # test: same model, same user_id % 4 group
BEST_OOT = max(MODELS, key=lambda m_: average_precision_score(y_oot[tr], OOF_IN[m_][tr]))
P_TEST = {m_name: P_ALL[m_name][te] for m_name in MODELS}
print(f"\ntraining rows {tr.sum():,} ({int(y_oot[tr].sum()):,} churners, all scoring days), 4 fold models; test rows {te.sum():,} "
      f"({int(y_oot[te].sum()):,} churners, {100 * y_oot[te].mean():.2f}%); best model (chosen on the training months) = {BEST_OOT}")


def day_metrics(p, yy):
    """PR-AUC, ROC-AUC, riskiest-2% precision and riskiest-10% precision / recall / lift for one set of scores."""
    keys_ = ["PR-AUC", "ROC-AUC", "top 2% precision %", "top 10% precision %", "top 10% recall %", "top 10% lift"]
    if yy.sum() == 0 or yy.sum() == len(yy):
        return dict.fromkeys(keys_, np.nan)
    prec, rec, lift, _ = top_k(p, yy, 0.10)
    return {"PR-AUC": average_precision_score(yy, p), "ROC-AUC": roc_auc_score(yy, p), "top 2% precision %": 100 * top_k(p, yy, 0.02)[0],
            "top 10% precision %": 100 * prec, "top 10% recall %": 100 * rec, "top 10% lift": lift}


def boot_interval(p, yy, users, fn, n=N_BOOT):
    """5th-95th percentile of fn over bootstrap resamples of customers."""
    cust, inv = np.unique(users, return_inverse=True); pos = pd.Series(np.arange(len(users))).groupby(inv).apply(np.array).to_numpy()
    vals = [fn(p[idx], yy[idx]) for idx in (np.concatenate(pos[rng_.integers(0, len(cust), len(cust))]) for _ in range(n))]
    return pd.DataFrame(vals).quantile([0.05, 0.95])


CHECK_METRICS = ["PR-AUC", "ROC-AUC", "top 2% precision %", "top 10% precision %", "top 10% lift"]
per_rows, chk_rows = [], []
for s_ in TEST_SCORING_DAYS:
    mi, mt = tr & (sd_oot == s_), te & (sd_oot == s_)
    if y_oot[mt].sum() < 5:
        print(f"  scoring day {s_}: {int(y_oot[mt].sum())} test churners so far (fewer than 5), not judged yet")
        continue
    pt_best = np.full(len(y_oot), np.nan); pt_best[te] = P_TEST[BEST_OOT]
    for set_, p_, m_ in [("test", pt_best[mt], mt), ("in-time", OOF_IN[BEST_OOT][mi], mi)]:
        per_rows.append({"set": set_, "scoring day": int(s_), "rows": int(m_.sum()), "churn %": 100 * y_oot[m_].mean(),
                         **scores(p_, y_oot[m_], sd_oot[m_])})
    for m_name in MODELS:
        pt = np.full(len(y_oot), np.nan); pt[te] = P_TEST[m_name]
        it, ot = day_metrics(OOF_IN[m_name][mi], y_oot[mi]), day_metrics(pt[mt], y_oot[mt])
        ci = boot_interval(pt[mt], y_oot[mt], uid_oot[mt], day_metrics)
        row_ = {"model": m_name, "scoring day": int(s_), "test rows": int(mt.sum()), "test churners": int(y_oot[mt].sum()),
                "churn % in-time": round(100 * y_oot[mi].mean(), 2), "churn % test": round(100 * y_oot[mt].mean(), 2)}
        for k_ in CHECK_METRICS:
            lo_, hi_ = ci[k_].iloc[0], ci[k_].iloc[1]
            row_ |= {f"{k_} in-time": round(it[k_], 3), f"{k_} test": round(ot[k_], 3), f"{k_} test 90% low": round(lo_, 3),
                     f"{k_} test 90% high": round(hi_, 3),
                     f"{k_} holds": "yes" if lo_ <= it[k_] <= hi_ else ("test HIGHER" if it[k_] < lo_ else "test LOWER")}
        chk_rows.append(row_)
PER_DAY = pd.DataFrame(per_rows)
PER_DAY_TEST = PER_DAY[PER_DAY["set"] == "test"].drop(columns="set").set_index("scoring day")       # same columns as churn_15d_model
PER_DAY_INTIME = PER_DAY[PER_DAY["set"] == "in-time"].drop(columns="set").set_index("scoring day")
OOT_CHECK = pd.DataFrame(chk_rows)
print(f"\nTEST MONTHS by scoring day ({BEST_OOT}), every metric (same layout as churn_15d_model's per-day table):")
print(PER_DAY_TEST.round(3).to_string())
print(f"\nTRAINING MONTHS (in-time, 4-fold) by scoring day ({BEST_OOT}), same layout:")
print(PER_DAY_INTIME.round(3).to_string())
print(f"\nCHECK per scoring day ({BEST_OOT}): in-time value vs the test's 90% interval, one column per metric")
display(OOT_CHECK[OOT_CHECK["model"] == BEST_OOT].drop(columns="model"))
for m_name in MODELS:
    h_ = OOT_CHECK.loc[OOT_CHECK["model"] == m_name, [f"{k_} holds" for k_ in CHECK_METRICS]].to_numpy().ravel()
    print(f"{m_name}: holds on {int((h_ == 'yes').sum())} of {len(h_)} day x metric checks; "
          f"test lower on {int((h_ == 'test LOWER').sum())}, test higher on {int((h_ == 'test HIGHER').sum())}")

# ---- pooled over the test scoring days: all 13 metrics; in-time rows resampled to the test's mix of scoring days ----
n_te_day = pd.Series(sd_oot[te]).value_counts().sort_index()
scale_ = min((tr & (sd_oot == s_)).sum() / n_ for s_, n_ in n_te_day.items())          # largest sample every day can supply
pool_idx = np.concatenate([rng_.choice(np.where(tr & (sd_oot == s_))[0], int(np.floor(n_ * scale_)), replace=False)
                           for s_, n_ in n_te_day.items()])
mix_ = pd.DataFrame({"test rows": n_te_day, "test share %": 100 * n_te_day / n_te_day.sum(),
                     "in-time rows": pd.Series(sd_oot[pool_idx]).value_counts().sort_index()})
mix_["in-time share %"] = 100 * mix_["in-time rows"] / mix_["in-time rows"].sum()
assert (mix_["test share %"] - mix_["in-time share %"]).abs().max() < 0.1, "pooled day mix differs"
assert len(np.unique(pool_idx)) == len(pool_idx), "a pooled in-time row is used twice"
rows_ = []
for m_name in MODELS:
    rows_.append({"score": "out-of-time (test months)", "role": "current", "model": m_name, **scores(P_TEST[m_name], y_oot[te], sd_oot[te])})
    rows_.append({"score": "in-time (train months, test's day mix)", "role": "current", "model": m_name,
                  **scores(OOF_IN[m_name][pool_idx], y_oot[pool_idx], sd_oot[pool_idx])})
rule_ = (fin["return_deepest_step"] * 1000 - fin["return_days_since_deepest"].clip(upper=999)).to_numpy(float)[te]
for role_, p_ in [("random", rng_.random(te.sum())), ("simple rule", rule_)]:
    rows_.append({"score": "out-of-time (test months)", "role": role_, "model": "no model", **scores(p_, y_oot[te], sd_oot[te])})
ALL_SCORES_OOT = pd.DataFrame(rows_).set_index(["score", "role", "model"])[METRICS]      # same layout as churn_15d_model's all_scores
TEST_SCORES = ALL_SCORES_OOT.loc[("out-of-time (test months)", "current", BEST_OOT)]
INTIME_SCORES = ALL_SCORES_OOT.loc[("in-time (train months, test's day mix)", "current", BEST_OOT)]
print(f"\nPOOLED over scoring days {TEST_SCORING_DAYS} (all metrics; riskiest x% = one cutoff over all rows):")
display(ALL_SCORES_OOT.round(3).reset_index())
ci_ = boot_interval(P_TEST[BEST_OOT], y_oot[te], uid_oot[te],
                    lambda p_, yy: {"PR-AUC": average_precision_score(yy, p_), "top 2% precision %": 100 * top_k(p_, yy, 0.02)[0]})
print(f"best model ({BEST_OOT}) test PR-AUC {TEST_SCORES['PR-AUC']:.3f} (90% interval {ci_['PR-AUC'].iloc[0]:.3f}-{ci_['PR-AUC'].iloc[1]:.3f}) "
      f"vs in-time {INTIME_SCORES['PR-AUC']:.3f}; riskiest 2% precision {TEST_SCORES['top 2% precision %']:.1f}% "
      f"({ci_['top 2% precision %'].iloc[0]:.1f}-{ci_['top 2% precision %'].iloc[1]:.1f}%) vs in-time {INTIME_SCORES['top 2% precision %']:.1f}%")

# ---- the comparison is like for like: what is the same on both sides ----
fold_users = pd.Series(fold_oot[tr]).groupby(fold_oot[tr]).size()
SAME = pd.DataFrame([
    {"item": "features", "in-time (training months)": f"{len(COLS_OOT)} columns, blocks: {', '.join(CURRENT_BLOCKS)}", "test (test months)": "same columns, same code"},
    {"item": "model settings", "in-time (training months)": "MODELS (same as churn_15d_model)", "test (test months)": "same"},
    {"item": "models that score the rows", "in-time (training months)": "4 models, each trained on 3 of 4 training groups (user_id % 4); "
     "a row is scored by the model that did not train on its group", "test (test months)": "the same 4 models; a test customer goes to the model of its user_id % 4 group"},
    {"item": "rows the models learn from", "in-time (training months)": f"{int(tr.sum()):,} training rows, all scoring days, final labels only", "test (test months)": "same models, nothing learned from the test months"},
    {"item": "who is scored", "in-time (training months)": "eligibility as of the scoring day", "test (test months)": "same rule"},
    {"item": "label", "in-time (training months)": f"churn request in the next {WINDOW} days; final {LABEL_BUFFER_DAYS} days after the window", "test (test months)": "same rule"},
    {"item": "scoring days compared", "in-time (training months)": ", ".join(str(s_) for s_ in TEST_SCORING_DAYS), "test (test months)": "same"},
    {"item": "pooled day mix (% of rows on days " + ", ".join(str(s_) for s_ in n_te_day.index) + ")",
     "in-time (training months)": " / ".join(f"{v_:.1f}" for v_ in mix_["in-time share %"]), "test (test months)": " / ".join(f"{v_:.1f}" for v_ in mix_["test share %"])},
    {"item": "model type reported", "in-time (training months)": f"{BEST_OOT} (chosen on the training months)", "test (test months)": "same"},
    {"item": "riskiest x% / metrics", "in-time (training months)": "same scores() function, one cutoff over the rows compared", "test (test months)": "same"}])
print("\nLIKE-FOR-LIKE CHECK: what the in-time and test numbers share")
print(SAME.to_string(index=False))
print("\npooled rows per scoring day:"); print(mix_.round(2).to_string())

# ---- calibration: predicted vs actual churn per scoring day (best model) ----
cal = pd.DataFrame({"day": sd_oot[te], "predicted %": 100 * P_TEST[BEST_OOT], "actual %": 100 * y_oot[te]}).groupby("day").mean().round(2)
cal["in-time predicted %"] = pd.Series(100 * OOF_IN[BEST_OOT][tr & on_days]).groupby(sd_oot[tr & on_days]).mean().round(2).to_numpy()
cal["in-time actual %"] = pd.Series(100 * y_oot[tr & on_days]).groupby(sd_oot[tr & on_days]).mean().round(2).to_numpy()
OOT_CALIBRATION = cal
print(f"\nCALIBRATION ({BEST_OOT}): mean predicted vs actual churn per scoring day; a big gap on the test = drift")
print(OOT_CALIBRATION.to_string())

# ---- call-list sizes on the test rows (best model, riskiest share of all test rows) ----
o_ = np.argsort(-P_TEST[BEST_OOT]); yt_ = y_oot[te]; rows_ = []
for frac in [0.01, 0.02, 0.05, 0.10]:
    k_ = max(1, int(frac * len(yt_))); h_ = int(yt_[o_[:k_]].sum())
    rows_.append({"call the riskiest": f"{100 * frac:.0f}%", "calls": k_, "precision %": round(100 * h_ / k_, 1),
                  "lift": round(h_ / k_ / yt_.mean(), 1), "recall %": round(100 * h_ / max(yt_.sum(), 1), 1), "churners reached": h_})
OOT_LISTS = pd.DataFrame(rows_)
print(f"\nCALL-LIST SIZES on the test rows ({BEST_OOT})"); print(OOT_LISTS.to_string(index=False))


# COMMAND ----------

# =============================================================================
#  MLFLOW: log this run to churn_15d_oot_experiment (open it in this folder)
#    run name "OOT <VERSION> | train <months> -> test <months>, days <TEST_SCORING_DAYS> | data to <date>"
#    metrics, same names as churn_15d_model, measured on the TEST months (best model, pooled over TEST_SCORING_DAYS):
#      1_pr_auc  2_roc_auc  3_within_day_pr_auc  4_precision_top10  5_recall_top10  6_accuracy_top10
#      7_precision_top5  8_recall_top5  9_accuracy_top5  10_precision_top2  11_recall_top2  12_precision_top1  13_recall_top1
#    intime_<same name> = the training months on the same scoring days (4-fold, resampled to the test's mix of days)
#    gap_pr_auc / gap_precision_top2 = test minus in-time (negative = weaker on later joiners)
#    attached (same layout as churn_15d_model: one column per metric):
#      per_scoring_day.csv (test months by scoring day), per_scoring_day_intime.csv (training months, same days),
#      all_scores.csv (score / role / model / every metric), per_day_check.csv (in-time vs the test's 90% interval),
#      comparison_setup.csv (what is the same on both sides), coverage.csv, calibration.csv, call_lists.csv, sanity_checks.csv
#    logged only when LOG_RUN is True and no sanity check failed
# =============================================================================
HEADLINE = {"1_pr_auc": "PR-AUC", "2_roc_auc": "ROC-AUC", "3_within_day_pr_auc": "within-day PR-AUC",
            "4_precision_top10": "top 10% precision %", "5_recall_top10": "top 10% recall %", "6_accuracy_top10": "top 10% accuracy %",
            "7_precision_top5": "top 5% precision %", "8_recall_top5": "top 5% recall %", "9_accuracy_top5": "top 5% accuracy %",
            "10_precision_top2": "top 2% precision %", "11_recall_top2": "top 2% recall %",
            "12_precision_top1": "top 1% precision %", "13_recall_top1": "top 1% recall %"}
RUN_NAME = (f"OOT {VERSION} | train {'+'.join(TRAIN_MONTHS)} -> test {'+'.join(TEST_MONTHS)}, days "
            f"{min(TEST_SCORING_DAYS)}-{max(TEST_SCORING_DAYS)} | data to {DATA_END:%d-%b-%Y}")
if not LOG_RUN:
    print("not logged to MLflow (LOG_RUN = False)")
elif not SANITY_OK:
    print("NOT logged to MLflow: a sanity check failed (section 3)")
else:
    try:
        import mlflow
        mlflow.set_experiment(MLFLOW_EXPERIMENT)
        with mlflow.start_run(run_name=RUN_NAME):
            mlflow.set_tags({"version": VERSION, "change": CHANGE, "cohort": COHORT_TAG,
                             "train_months": ", ".join(TRAIN_MONTHS), "test_months": ", ".join(TEST_MONTHS)})
            mlflow.log_params({"data_end": f"{DATA_END:%Y-%m-%d}", "best_model": BEST_OOT, "blocks": ", ".join(CURRENT_BLOCKS),
                               "test_scoring_days": ", ".join(str(s_) for s_ in TEST_SCORING_DAYS), "final_rows": len(fin),
                               "train_rows": int(tr.sum()), "test_rows": int(te.sum()), "test_churners": int(y_oot[te].sum())})
            mlflow.log_metrics({k_: float(TEST_SCORES[m_]) for k_, m_ in HEADLINE.items()})
            mlflow.log_metrics({f"intime_{k_}": float(INTIME_SCORES[m_]) for k_, m_ in HEADLINE.items()})
            mlflow.log_metrics({"gap_pr_auc": float(TEST_SCORES["PR-AUC"] - INTIME_SCORES["PR-AUC"]),
                                "gap_precision_top2": float(TEST_SCORES["top 2% precision %"] - INTIME_SCORES["top 2% precision %"]),
                                "test_churn_pct": float(100 * y_oot[te].mean())})
            mlflow.log_text(COVERAGE["rows"].to_csv(), "coverage.csv")
            mlflow.log_text(PER_DAY_TEST.round(5).to_csv(), "per_scoring_day.csv")
            mlflow.log_text(PER_DAY_INTIME.round(5).to_csv(), "per_scoring_day_intime.csv")
            mlflow.log_text(OOT_CHECK.to_csv(index=False), "per_day_check.csv")
            mlflow.log_text(ALL_SCORES_OOT.round(5).reset_index().to_csv(index=False), "all_scores.csv")
            mlflow.log_text(OOT_CALIBRATION.to_csv(), "calibration.csv")
            mlflow.log_text(OOT_LISTS.to_csv(index=False), "call_lists.csv")
            mlflow.log_text(SANITY.to_csv(index=False), "sanity_checks.csv")
            mlflow.log_text(SAME.to_csv(index=False), "comparison_setup.csv")
        print(f"MLflow: '{RUN_NAME}' logged to {MLFLOW_EXPERIMENT} ({len(HEADLINE)} test metrics + in-time and gap)")
    except Exception as err:
        print(f"MLflow logging skipped ({type(err).__name__}: {err}); the results above are unaffected")


# COMMAND ----------

# =============================================================================
#  CHART: in-time vs out-of-time per scoring day (best model), with the test's 90% interval
# =============================================================================
import matplotlib.pyplot as plt
d_ = OOT_CHECK[OOT_CHECK["model"] == BEST_OOT]
panels_ = ["PR-AUC", "ROC-AUC", "top 2% precision %", "top 10% lift"]
fig, axes = plt.subplots(1, len(panels_), figsize=(20, 4), facecolor="#fcfcfb")
for ax, k_ in zip(axes, panels_):
    lo, hi, tv = d_[f"{k_} test 90% low"], d_[f"{k_} test 90% high"], d_[f"{k_} test"]
    ax.plot(d_["scoring day"], d_[f"{k_} in-time"], marker="o", color="#86b6ef", label="in-time (training months, 4-fold)")
    ax.errorbar(d_["scoring day"], tv, yerr=[tv - lo, hi - tv], marker="o", color="#eb6834", capsize=3,
                label="out-of-time (test months), 90% interval")
    ax.set_title(k_, loc="left", fontsize=10); ax.set_xlabel("scoring day"); ax.set_xticks(TEST_SCORING_DAYS); ax.set_facecolor("#fcfcfb")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
axes[0].legend(fontsize=8)
fig.suptitle(f"Does the model hold on later joiners? {BEST_OOT}, trained on {', '.join(TRAIN_MONTHS)}, tested on {', '.join(TEST_MONTHS)}",
             x=0.01, ha="left")
fig.tight_layout(); plt.show()


# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Every out-of-time run (MLflow)

# COMMAND ----------

# =============================================================================
#  EVERY OUT-OF-TIME RUN (read from MLflow; nothing is recomputed). Test metrics, the in-time ones (intime_...) and the gaps
# =============================================================================
import mlflow
import matplotlib.pyplot as plt
runs = mlflow.search_runs(experiment_names=[MLFLOW_EXPERIMENT], order_by=["attributes.start_time ASC"])
lead = ["1_pr_auc", "intime_1_pr_auc", "gap_pr_auc", "10_precision_top2", "intime_10_precision_top2", "gap_precision_top2",
        "12_precision_top1", "intime_12_precision_top1", "11_recall_top2", "test_churn_pct"]
metric_cols = [f"metrics.{m_}" for m_ in lead] + sorted(c_ for c_ in runs.columns if c_.startswith("metrics.") and c_[8:] not in lead)
cols = ["tags.mlflow.runName", "params.data_end", "params.test_scoring_days", "params.test_rows", "params.test_churners",
        "params.best_model"] + metric_cols
OOT_RUNS = runs[[c_ for c_ in cols if c_ in runs]].rename(columns=lambda c_: c_.split(".")[-1]).rename(columns={"runName": "run"}).round(4)
print(f"{len(OOT_RUNS)} runs in {MLFLOW_EXPERIMENT}")
display(OOT_RUNS)
if len(OOT_RUNS):
    fig, axes = plt.subplots(1, 2, figsize=(14, 3.8), facecolor="#fcfcfb")
    for ax, (k_, title) in zip(axes, [("1_pr_auc", "PR-AUC"), ("10_precision_top2", "precision, riskiest 2% (%)")]):
        x_ = range(len(OOT_RUNS))
        ax.plot(x_, OOT_RUNS.get(f"intime_{k_}"), marker="o", color="#86b6ef", label="in-time (training months)")
        ax.plot(x_, OOT_RUNS.get(k_), marker="o", color="#eb6834", label="out-of-time (test months)")
        ax.set_xticks(list(x_), OOT_RUNS["data_end"].astype(str), rotation=45, fontsize=7)
        ax.set_title(title, loc="left", fontsize=10); ax.set_facecolor("#fcfcfb")
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
    axes[0].legend(fontsize=8); fig.tight_layout(); plt.show()
