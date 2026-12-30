# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_features: data and features (run by the other notebooks with `%run ./churn_15d_features`)
# MAGIC Builds `FEATURE_TABLE`: one row per customer per scoring day S (15, 30, 45, 60, 75 after joining), with every feature
# MAGIC measured **as of S** (only what happened and was recorded before S), the label `churn_next15` and `label_final`.
# MAGIC Cells: setup and outcomes · app events · service requests · days since joining · checkout facts and upsells · app behaviour ·
# MAGIC eligibility · feature table · model helpers. Every feature is explained in the feature dictionary in `churn_15d_history`.
# MAGIC Settings come from `churn_15d_config`. Analysis tables print only with `VERBOSE = True`.

# COMMAND ----------

# =============================================================================
#  SETUP: August-2026 joiners, their outcome within 90 days, and who is measured in each month
#    acquired   = first rental item (not cancelled) delivered or activated in Aug-2026
#    churned    = placed the return request behind their first FULL pickup within 90 days of joining
#    decision day = the day of that request (the pickup may come later, a median 4 days after)
#    measured   = customers with a MoEngage id who are still undecided when the month starts
# =============================================================================
import numpy as np
import pandas as pd
from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")   # toPandas() returns UTC timestamps
pd.set_option("display.width", 220)

ACQ_FROM, ACQ_TO = globals().get("ACQ_FROM", "2026-08-01"), globals().get("ACQ_TO", "2026-08-31")   # from churn_15d_config
COHORT_TAG = ACQ_FROM[:7]                     # names the saved feature table, e.g. 2026-08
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
print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} customers joined in August 2026; {n_ch:,} ({n_ch / len(k):.1%}) churned "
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

# MAGIC %md
# MAGIC ## Optional block: service requests (product concerns)
# MAGIC Switch: `USE_SERVICE_REQUESTS` in the cell below. On = the customer's product concerns (submitted, still open, service
# MAGIC required, replacement, reopened, days since the last one) are added as features and compared as
# MAGIC "+ return depth + service requests". Off (or this cell deleted) = the notebook runs exactly as v5.

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: SERVICE REQUESTS (product concerns the customer raised)   added 19-Nov-2026, version v6
#  (run the setup and app-events cells first; the feature-table cell below picks this block up)
#
#  TO REMOVE THIS BLOCK: set USE_SERVICE_REQUESTS = False (or delete this cell) and run the notebook from the top.
#  No other cell needs a change: the feature-table, model, run-log and weights cells use whatever blocks are in
#  OPTIONAL_BLOCKS (set to {} in the setup cell), and this cell is the only one that adds to it.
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
#    with a concern churn about half as often (they are getting a product fixed, not leaving). The view printed by the
#    feature-table cell shows this
# =============================================================================
USE_SERVICE_REQUESTS = True
SR_BLOCK = "service requests"
SR_FEATURES = ["concern_submitted", "concern_days_since_last", "concern_open_at_S", "service_required", "replacement",
               "concern_reopened"]
CONCERNS = "furlenco_silver.order_management_systems_evolve.product_concerns"
TRANSITIONS = "furlenco_silver.order_management_systems_evolve.state_transitions"
SR_STATES = ["UNDER_REVIEW", "SERVICE_REQUIRED", "REPLACEMENT_SUGGESTED", "REPLACEMENT_REQUIRED", "ADDRESSED", "REJECTED",
             "CANCELLED", "REOPENED"]

if USE_SERVICE_REQUESTS:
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

    def view_service_requests(lab):
        """Churn in the next 15 days: return-flow recency (rows) x concern submitted before S (columns)."""
        rec = lab["return_flow_recency_bucket"]
        has = np.where(lab["concern_submitted"] > 0, "concern before S", "no concern")
        t = lab.groupby([rec, has])["churn_next15"].agg(["size", "mean"]).unstack()
        t.columns = [f"{b}: {'rows' if a == 'size' else 'churn %'}" for a, b in t.columns]
        t[[c_ for c_ in t if "churn %" in c_]] = (100 * t[[c_ for c_ in t if "churn %" in c_]]).round(1)
        return t.reindex(REC_LABELS)

    OPTIONAL_BLOCKS[SR_BLOCK] = {"features": SR_FEATURES, "build": build_service_requests, "view": view_service_requests}
    n_users = SR_CONCERNS["user_id"].nunique()
    print(f"service requests: {len(SR_CONCERNS):,} submitted concerns from {n_users:,} customers, days 0-{CHURN_DAYS}; "
          f"{int(SR_CONCERNS['service'].notna().sum()):,} reached SERVICE_REQUIRED, "
          f"{int(SR_CONCERNS['replacement'].notna().sum()):,} a replacement, {int(SR_CONCERNS['reopened'].notna().sum()):,} reopened")
    print(f"block '{SR_BLOCK}' registered: {len(SR_FEATURES)} features -> {SR_FEATURES}")
else:
    OPTIONAL_BLOCKS.pop(SR_BLOCK, None)
    print(f"block '{SR_BLOCK}' is OFF (USE_SERVICE_REQUESTS = False): the model runs without it")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional block: days since joining
# MAGIC Switch: `USE_DAYS_SINCE_JOINING`. The scoring day as a feature: every lock-in ends about day 91, so churn requests
# MAGIC cluster just before it. Known when scoring, so not future data. It says when, not who.

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: DAYS SINCE JOINING   added 19-Nov-2026, version v7
#  TO REMOVE THIS BLOCK: set USE_DAYS_SINCE_JOINING = False (or delete this cell) and run the notebook from the top.
#
#    feature : days_since_joining = the scoring day S (15, 30, 45, 60 or 75)
#    why     : every August joiner's lock-in ends about 91 days after joining (items.min_tenure_end_date; 99.6% between
#              day 80 and day 95), and customers ask to leave just before it ends. Churn in the next 15 days is 1.3% on
#              day 15 and 7.8% on day 75. The day is known when the model scores, so this is not future data
#    caveat  : it says WHEN a customer is at risk, not WHO. It cannot raise the within-day PR-AUC (model cell) on its own,
#              so judge every other block on that number
#    not used: items.tenure_start_date / tenure_end_date / tenure_in_months: they are rewritten at every renewal
#              (56,024 of 59,071 one-month August items no longer start at activation), so they would leak the future
# =============================================================================
USE_DAYS_SINCE_JOINING = True
TENURE_BLOCK, TENURE_FEATURES = "days since joining", ["days_since_joining"]

if USE_DAYS_SINCE_JOINING:
    def build_days_since_joining(keys):
        """days_since_joining per (user_id, S) row of `keys`: the scoring day itself."""
        return keys.assign(days_since_joining=keys["S"]).set_index(["user_id", "S"])[TENURE_FEATURES].astype(int)

    OPTIONAL_BLOCKS[TENURE_BLOCK] = {"features": TENURE_FEATURES, "build": build_days_since_joining}
    print(f"block '{TENURE_BLOCK}' registered: {TENURE_FEATURES}")
else:
    OPTIONAL_BLOCKS.pop(TENURE_BLOCK, None)
    print(f"block '{TENURE_BLOCK}' is OFF (USE_DAYS_SINCE_JOINING = False)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional blocks: checkout facts and upsell orders
# MAGIC Switches: `USE_CHECKOUT_FACTS`, `USE_UPSELL_ORDERS`. What the customer bought at joining and whether they ordered more after joining (before the scoring day).
# MAGIC
# MAGIC ## Why the checkout facts and upsells are in the model
# MAGIC Churn in the next 15 days by each fact (August-2026 joiners, all scoring days with a final label, data to 18-Nov-2026, v7.1 rules). The cell
# MAGIC below recomputes this table from the live data every run ("[checkout facts]" view in the feature-table output).
# MAGIC
# MAGIC | Feature | What it is | Churn in the next 15 days | Why it helps |
# MAGIC |---|---|---|---|
# MAGIC | `join_items` | items ordered at joining | 1 item 3.43% → 2: 2.84% → 3–4: 2.18% → 5+: 1.93% | a furnished home is harder to undo |
# MAGIC | `join_payable` | amount paid at checkout (₹, incl. tax) | <700: 3.26%, 700–1,100: 3.57% → 2,000+: 1.98% | bigger commitment, lower churn |
# MAGIC | `join_discount` | discount given (₹) | <180: 3.22% → 700+: 1.92% | follows basket size; bigger baskets get bigger discounts |
# MAGIC | `join_discount_share` | discount ÷ (paid + discount) | 30–40%: 2.21% vs <20%: 3.09% | separates "came for the deal" from basket size |
# MAGIC | `join_volume_cft` | delivery volume | <15: 3.16% → 48+: 2.10% | bulky items (beds, wardrobes) stay longer than small ones |
# MAGIC | `src_*` (platform) | platform of the joining order | mobile web 3.58%, Android 2.78%, web 2.58%, iOS 2.41% | mobile-web buyers commit less |
# MAGIC | `upsell_orders_before_S` | live orders placed after joining, before the scoring day | none 2.91% → 1: 1.20% → 2+: 0.82% | a customer ordering more is not planning to leave |
# MAGIC
# MAGIC **Rules (checked 20-Nov-2026):** everything is as of the scoring day. An order or item counts only if it was not cancelled
# MAGIC before that day (its state today is never used, because it may have been cancelled later). A cancelled upsell therefore
# MAGIC drops out from the day it was cancelled; most are cancelled the same day they are placed.

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCKS: CHECKOUT FACTS and UPSELL ORDERS   added 19-Nov-2026 (v7), cancellation rules fixed 20-Nov-2026 (v7.1)
#  TO REMOVE A BLOCK: set its switch to False (or delete this cell for both) and run the notebook from the top.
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
#    why     : see the "Why the checkout facts and upsells are in the model" table above this cell
# =============================================================================
USE_CHECKOUT_FACTS = True
USE_UPSELL_ORDERS = True
ORDERS = "furlenco_silver.order_management_systems_evolve.orders"
TRANSITIONS = "furlenco_silver.order_management_systems_evolve.state_transitions"
CHECKOUT_BLOCK, UPSELL_BLOCK = "checkout facts", "upsell orders"
CHECKOUT_FEATURES = ["join_items", "join_payable", "join_discount", "join_discount_share", "join_volume_cft",
                     "src_ios", "src_android", "src_mweb", "src_web"]
UPSELL_FEATURES = ["upsell_orders_before_S"]

if USE_CHECKOUT_FACTS or USE_UPSELL_ORDERS:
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

    def view_checkout_facts(lab):
        """The 'why' table: churn in the next 15 days by each checkout fact (rows with a final label)."""
        parts = [("join_items", [-1, 1, 2, 4, 1e9], ["1", "2", "3-4", "5+"]),
                 ("join_payable", [-1, 700, 1100, 2000, 1e9], ["<700", "700-1,100", "1,100-2,000", "2,000+"]),
                 ("join_discount", [-1, 180, 340, 700, 1e9], ["<180", "180-340", "340-700", "700+"]),
                 ("join_discount_share", [-1, 0.2, 0.3, 0.4, 1], ["<20%", "20-30%", "30-40%", "40%+"]),
                 ("join_volume_cft", [-1, 15, 25, 48, 1e9], ["<15", "15-25", "25-48", "48+"])]
        rows = []
        for col, bins, labels in parts:
            g = lab.groupby(pd.cut(lab[col], bins, labels=labels), observed=True)["churn_next15"].agg(["size", "mean"])
            rows += [{"feature": col, "group": i, "rows": int(r_["size"]), "churn %": round(100 * r_["mean"], 2)} for i, r_ in g.iterrows()]
        src_name = np.select([lab[f"src_{s_}"] == 1 for s_ in ["ios", "android", "mweb", "web"]], ["iOS", "Android", "mobile web", "web"], "other")
        g = lab.groupby(src_name)["churn_next15"].agg(["size", "mean"])
        rows += [{"feature": "platform", "group": i, "rows": int(r_["size"]), "churn %": round(100 * r_["mean"], 2)} for i, r_ in g.iterrows()]
        return pd.DataFrame(rows).set_index(["feature", "group"])

    def build_upsell_orders(keys):
        """Upsell orders placed after the joining day and before S, and not cancelled before S."""
        ux = UPSELLS.merge(keys, on="user_id")
        n = ux[(ux["day_n"] < ux["S"]) & live(ux, ux["S"])].groupby(["user_id", "S"]).size()
        return (n.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]])).fillna(0).astype(int)
                .rename("upsell_orders_before_S").to_frame())

    def view_upsell_orders(lab):
        """Churn in the next 15 days by live upsell orders before S."""
        b = pd.cut(lab["upsell_orders_before_S"], [-1, 0, 1, 1e9], labels=["0", "1", "2+"])
        t = lab.groupby(b, observed=True)["churn_next15"].agg(rows="size", churn_rate_pct="mean")
        t["churn_rate_pct"] = (100 * t["churn_rate_pct"]).round(2)
        t.index.name = "live upsell orders before S"
        return t

for name_, on_, spec_ in [
        (CHECKOUT_BLOCK, USE_CHECKOUT_FACTS,
         lambda: {"features": CHECKOUT_FEATURES, "build": build_checkout_facts, "view": view_checkout_facts}),
        (UPSELL_BLOCK, USE_UPSELL_ORDERS,
         lambda: {"features": UPSELL_FEATURES, "build": build_upsell_orders, "view": view_upsell_orders})]:
    if on_:
        OPTIONAL_BLOCKS[name_] = spec_()
        print(f"block '{name_}' registered: {OPTIONAL_BLOCKS[name_]['features']}")
    else:
        OPTIONAL_BLOCKS.pop(name_, None)
        print(f"block '{name_}' is OFF")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional block: app behaviour (autopay / renewal, tenure extension, shopping)
# MAGIC Switch: `USE_APP_BEHAVIOUR`. Three groups of MoEngage events found by the event screen further down (churners vs
# MAGIC non-churners, before the scoring day) that also raised the within-day PR-AUC in a 4-fold test:
# MAGIC * **Autopay / renewal pages:** customers renewing month by month without autopay churn more.
# MAGIC * **Tenure extension:** customers checking or extending their minimum tenure churn less (they are committing).
# MAGIC * **Shopping:** customers still browsing, adding to cart and ordering churn less.

# COMMAND ----------

# =============================================================================
#  OPTIONAL BLOCK: APP BEHAVIOUR   added 20-Nov-2026, version v8
#  TO REMOVE THIS BLOCK: set USE_APP_BEHAVIOUR = False (or delete this cell) and run the notebook from the top.
#
#    source  : MoEngage events of the cohort (same table and IST-day rule as the app-events cell)
#    families and features (each: events on days 0..S-1, and days from the last one to S, 999 = never):
#      autopay_renewal   Autopay Pitch Denied, Autopay Pitch Opened, Renewal Summary autopay toggle,
#                        Renewal Success Page Opened, Renewal Payment Initiated
#      tenure_extension  Min Tenure Check Opened / Dismissed / Proceeded, Tenure changed on bulk tenure
#      shopping          Product Added to Cart, Variant tapped, Order Summary Loaded, Offers and Discounts Applied,
#                        Order Placed, SFD Selection Success Screen Loaded
#    why     : chosen from the event screen (cell "EVENT SCREEN" below) and kept because together they raised the 4-fold
#              within-day PR-AUC on top of v7.1 (gradient boosting 0.137 -> 0.151, 4 / 4 folds, no metric worse).
#              Tested and NOT added: product-issue pages, UNLMTD pages, app opens, app-review prompt, SMS Sent
#              (SMS follows the tenure calendar: pooled PR-AUC up, within-day not)
# =============================================================================
USE_APP_BEHAVIOUR = True
APP_BLOCK = "app behaviour"
APP_FAMILIES = {
    "autopay_renewal": ["Autopay Pitch Denied", "Autopay Pitch Opened", "Renewal Summary autopay toggle",
                        "Renewal Success Page Opened", "Renewal Payment Initiated"],
    "tenure_extension": ["Min Tenure Check Opened", "Min Tenure Check Dismissed", "Min Tenure Check Proceeded",
                         "Tenure changed on bulk tenure"],
    "shopping": ["Product Added to Cart", "Variant tapped", "Order Summary Loaded", "Offers and Discounts Applied",
                 "Order Placed", "SFD Selection Success Screen Loaded"]}
APP_FEATURES = [f"{fam}_{col}" for fam in APP_FAMILIES for col in ["events", "days_since_last"]]

if USE_APP_BEHAVIOUR:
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

    def view_app_behaviour(lab):
        """Churn in the next 15 days: used each family before S or not, split by return-flow use before S."""
        rf = np.where(lab["return_flow_events"] > 0, "return-flow users", "no return-flow use")
        rows = []
        for fam in APP_FAMILIES:
            used = np.where(lab[f"{fam}_events"] > 0, "used", "not used")
            g = lab.groupby([rf, used])["churn_next15"].agg(["size", "mean"])
            for (grp, u), r_ in g.iterrows():
                rows.append({"family": fam, "customers": grp, "family used before S": u, "rows": int(r_["size"]),
                             "churn %": round(100 * r_["mean"], 2)})
        return pd.DataFrame(rows).pivot_table(index=["family", "customers"], columns="family used before S",
                                              values=["churn %", "rows"]).round(2)

    OPTIONAL_BLOCKS[APP_BLOCK] = {"features": APP_FEATURES, "build": build_app_behaviour, "view": view_app_behaviour}
    print(f"block '{APP_BLOCK}' registered: {APP_FEATURES}")
else:
    OPTIONAL_BLOCKS.pop(APP_BLOCK, None)
    print(f"block '{APP_BLOCK}' is OFF (USE_APP_BEHAVIOUR = False)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Who is scored on each day (eligibility, v9)
# MAGIC A customer gets a row on scoring day S only if, **on that day**, they still hold at least one item delivered before S that
# MAGIC has not left their hands (picked up, swapped, bought, relocated or cancelled before S) and is not covered by a return
# MAGIC request **placed** before S (first PENDING state; not cancelled before S). Everything in this rule is known
# MAGIC on day S, so a live run can apply it too. Before v9 the rule used the customer's eventual churn decision, which a live
# MAGIC run cannot know.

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
#  FEATURE TABLE: one row per customer per scoring day S = 15, 30, 45, 60, 75 (run the two cells above first)
#    eligible : MoEngage id, and on day S still holds an item not covered by an open return request (eligibility cell, v9)
#    label    : churn_next15 = the churning request (behind the first FULL pickup) falls on days S..S+14: 15 days on every
#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days)
#    features : only events on days 0..S-1 (before the scoring day); timing = days back from S, never from the request
#    label_final : the window ended at least LABEL_BUFFER_DAYS before DATA_END (v9). A request only becomes visible once its
#               FULL pickup is done (median 6 days later, 99% within 24), so a younger label could still flip from 0 to 1
#    availability: app events count only if exported before S (avail_n < S)
#  Cost: events x 5 scoring days, about 2-3M rows in pandas.
# =============================================================================
S_DAYS = [15, 30, 45, 60, 75]
WINDOW = globals().get("WINDOW", 15)                       # from churn_15d_config
NEVER = 999                                   # days_since_* when the family was never used before S
LABEL_BUFFER_DAYS = globals().get("LABEL_BUFFER_DAYS", 30)                        # wait after the window before a label is final (pickup lag p99 = 24 days)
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

# ---- 2c. optional feature blocks: each one is added by its own cell (switch it off there to drop it) ----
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

if globals().get("VERBOSE", False):                         # analysis tables only with VERBOSE = True
    # return-flow recency vs churn in the next 15 days (rows with a final label)
    REC_VIEW = (lab.groupby("return_flow_recency_bucket")["churn_next15"].agg(rows="size", churned="sum", churn_rate_pct="mean")
                .reindex(REC_LABELS))
    REC_VIEW["churn_rate_pct"] = (100 * REC_VIEW["churn_rate_pct"]).round(2)
    print("\nchurn in the next 15 days by days since the last return-flow use (before the scoring day):")
    print(REC_VIEW.to_string())

    # return depth vs churn in the next 15 days (rows with a final label)
    DEPTH_VIEW = (lab.groupby("return_deepest_step_name")["churn_next15"].agg(rows="size", churned="sum", churn_rate_pct="mean")
                  .reindex(list(STEP_NAME.values())))
    DEPTH_VIEW["churn_rate_pct"] = (100 * DEPTH_VIEW["churn_rate_pct"]).round(2)
    print("\nchurn in the next 15 days by the deepest return step reached before the scoring day:")
    print(DEPTH_VIEW.to_string())
    used = lab[lab["return_flow_events"] > 0]
    DEPTH_X_REC = (100 * used.pivot_table(index="return_flow_recency_bucket", columns="return_deepest_step_name",
                                          values="churn_next15", aggfunc="mean")).round(1).reindex(REC_LABELS[:-1])
    print("\nchurn % in the next 15 days, return-flow users: last visit (rows) x deepest step (columns)")
    print(DEPTH_X_REC.to_string())

    # each optional block's own check (rows with a final label)
    for block, spec in OPTIONAL_BLOCKS.items():
        if spec.get("view"):
            print(f"\n[{block}] churn in the next 15 days:")
            print(spec["view"](lab).to_string())

    # dues circular check: dues days that are also return-flow days
    dd = ev.loc[ev["family"] == "dues", ["user_id", "day_n"]]
    rf = ev.loc[ev["family"] == "return flow", ["user_id", "day_n"]].assign(rf=1)
    same = dd.merge(rf, on=["user_id", "day_n"], how="left")["rf"].notna().mean()
    print(f"\ndues check: {same:.0%} of dues days also have a return-flow event on the same day "
          f"(high = dues partly reflects customers already leaving; the model is run with and without dues)")

# ---- 5. save ----
CSV_PATH = f"{globals().get('DATA_FOLDER', '/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d')}/churn_feature_table_{COHORT_TAG}.csv"
try:
    FEATURE_TABLE.to_csv(CSV_PATH, index=False)
    print(f"saved: {CSV_PATH}")
except Exception as err:                                                   # workspace files may be read-only on some clusters
    print(f"CSV not saved ({err}); FEATURE_TABLE is still in memory")
if globals().get("VERBOSE", False):
    display(FEATURE_TABLE.head(100))


# COMMAND ----------

# =============================================================================
#  MODEL HELPERS (shared by churn_15d_model and churn_15d_validation)
#    prep        : "days since" capped at 120, everything log-scaled (log(1 + x))
#    top_k       : flag the riskiest frac of rows: precision, recall, lift, accuracy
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
           "top 10% precision %", "top 10% recall %", "top 10% accuracy %"]


def scores(p, yt, days):
    """Every tracked metric for scores p on labels yt (days = scoring day of each row)."""
    out = {"PR-AUC": average_precision_score(yt, p), "within-day PR-AUC": within_day(p, yt, days), "ROC-AUC": roc_auc_score(yt, p)}
    for frac in (0.05, 0.10):
        prec, rec, _, acc = top_k(p, yt, frac)
        out |= {f"top {frac:.0%} precision %": 100 * prec, f"top {frac:.0%} recall %": 100 * rec,
                f"top {frac:.0%} accuracy %": 100 * acc}
    return out