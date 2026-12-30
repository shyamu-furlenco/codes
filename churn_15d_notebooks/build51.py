import json, os, shutil
os.makedirs("out51", exist_ok=True)
def load(n): return json.load(open(f"out50/churn_45d_{n}.ipynb"))
def src(nb, i): return "".join(nb["cells"][i]["source"])
def idx(nb, key): return next(i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and key in "".join(c["source"]))
def rep(nb, key, old, new, count=1):
    i = idx(nb, key); s = src(nb, i); assert s.count(old) == count, (key, old[:80], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
def code_cell(text): return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text.splitlines(True)}

MIX = '''# =============================================================================
#  OPTIONAL BLOCK: PRODUCT MIX AT JOINING   added 17-Dec-2026, version v20
#  TO DROP IT FROM THE MODEL: remove "product mix" from CURRENT_BLOCKS in the Settings cell.
#
#    source  : rental items delivered or activated within 3 days of joining (the basket ordered at checkout), with their product
#              type from plutus: items.catalog_item_id -> collection_products.product_id -> collections.label, PRODUCT_CONCERN only
#              (one type per product)
#    features: mix_appliance_items, mix_mattress_bed_items, mix_categories (product types in the basket), mix_furniture_only, and
#              cat_<type> = items of each product type that at least MIX_MIN_CUSTOMERS joiners of the cohort hold (rest: cat_other)
#    timing  : known at checkout, so the same on every scoring day
#    why     : strict test 17-Dec-2026 (trained on July-September joiners, scored on held-out July customers, 12 folds, judged on the
#              riskiest 10%): product mix + category counts 2.78% -> 2.89% precision per customer-week (gradient boosting, 9/12 folds;
#              logistic regression 12/12), per customer 6.8% -> 7.7%, out of time (train Jul+Aug, test Sep) +0.18 pts
# =============================================================================
MIX_BLOCK, MIX_MIN_CUSTOMERS = "product mix", 300
APPLIANCES = ["Washing Machine", "Refrigerator", "Livpure Water Purifier", "Drink Prime", "TV", "Microwave", "Air Conditioner", "Water Purifier"]
PLUTUS_CP, PLUTUS_C = "furlenco_silver.plutus_evolve.collection_products", "furlenco_silver.plutus_evolve.collections"

# ---- Spark reads (replaced in local tests) ----
prod_type_ = (spark.table(PLUTUS_CP).select(F.col("product_id").alias("catalog_item_id"), "collection_id")
              .join(spark.table(PLUTUS_C).filter(F.col("collection_type") == "PRODUCT_CONCERN")
                    .select(F.col("id").alias("collection_id"), F.col("label").alias("category")), "collection_id"))
cat_rows = (spark.table(ITEMS).filter(rental).join(cohort_sdf, "user_id")
            .filter(F.least("delivery_date", "activation_date") <= F.date_add("acquired", 3))
            .join(prod_type_, "catalog_item_id")
            .groupBy("user_id", "category").agg(F.count("*").alias("items"))
            .toPandas())

# ---- pandas from here ----
cat_rows = cat_rows[cat_rows["user_id"].isin(k["user_id"])]
mix_ = (cat_rows.assign(app=cat_rows["category"].isin(APPLIANCES) * cat_rows["items"], mb=cat_rows["category"].isin(["Mattress", "Bed"]) * cat_rows["items"])
        .groupby("user_id").agg(mix_appliance_items=("app", "sum"), mix_mattress_bed_items=("mb", "sum"), mix_categories=("category", "nunique")))
mix_["mix_furniture_only"] = (mix_["mix_appliance_items"] == 0).astype(int)
cnt_ = cat_rows.pivot_table(index="user_id", columns="category", values="items", aggfunc="sum").fillna(0)
keep_ = sorted(c_ for c_ in cnt_.columns if (cnt_[c_] > 0).sum() >= MIX_MIN_CUSTOMERS)
cnt_["other"] = cnt_.drop(columns=keep_).sum(axis=1)
cnt_ = cnt_[keep_ + ["other"]]
cnt_.columns = ["cat_" + "".join(ch if ch.isalnum() else "_" for ch in c_.lower()) for c_ in cnt_.columns]
MIX_TABLE = mix_.join(cnt_, how="outer").fillna(0)
MIX_FEATURES = list(MIX_TABLE.columns)
print(f"product mix: {len(MIX_TABLE):,} customers with a typed basket; {len(keep_)} product types kept: {', '.join(keep_)}")

def build_product_mix(keys):
    """Per (user_id, S): the joining basket (the same on every scoring day; 0 when the basket has no typed product)."""
    out = keys[["user_id"]].merge(MIX_TABLE, left_on="user_id", right_index=True, how="left").drop(columns="user_id")
    out.index = pd.MultiIndex.from_frame(keys[["user_id", "S"]])
    return out.fillna(0).astype(int)[MIX_FEATURES]

OPTIONAL_BLOCKS[MIX_BLOCK] = {"features": MIX_FEATURES, "build": build_product_mix}
print(f"block '{MIX_BLOCK}' registered: {len(MIX_FEATURES)} features")
'''
SMS = '''# =============================================================================
#  OPTIONAL BLOCK: ORDER-SYSTEM EVENTS   added 17-Dec-2026, version v20
#  TO DROP IT FROM THE MODEL: remove "order system events" from CURRENT_BLOCKS in the Settings cell.
#
#    source  : SMS events table (order_management_systems_evolve.events); the customer is data.userId, data.user_id or
#              data.item.userId; IST day of created_at
#    families and features (each: events on days 0..S-1 after joining, and days from the last one to S, 999 = never):
#      sms_settlement      SETTLEMENT_INITIATED (customer starts settling dues)
#      sms_overdue         RENEWAL_OVERDUE
#      sms_payfail         RENEWAL_PAYMENT_FAILED, RENEWAL_PAYMENT_ATTEMPT_FAILED, RENEWAL_PAYMENT_RETRY_WINDOW_EXPIRED
#      sms_autopay         PRODUCTS_AUTOPAY_UPDATED_EVENT
#      sms_renewal_paid    RENEWAL_PAYMENT_COMPLETED, RENEWAL_ORDERED, RENEWAL_APPLIED
#      sms_penalty         PENALTY_CREATED, PENALTY_OVERDUE
#      sms_up_for_renewal  RENTAL_PRODUCT_UP_FOR_RENEWAL
#    why     : strict test 17-Dec-2026 (same protocol as product mix): with product mix, riskiest 1% / 2% / 5% / 10% precision
#              12.8 / 8.8 / 4.7 / 2.78% -> 13.8 / 9.1 / 4.9 / 2.91%, PR-AUC 0.095 -> 0.107, both models, out of time +0.21 pts at 10%
# =============================================================================
SMS_BLOCK = "order system events"
SMS_EVENTS_TABLE = "furlenco_silver.order_management_systems_evolve.events"
SMS_FAMILIES = {
    "sms_settlement": ["SETTLEMENT_INITIATED"], "sms_overdue": ["RENEWAL_OVERDUE"],
    "sms_payfail": ["RENEWAL_PAYMENT_FAILED", "RENEWAL_PAYMENT_ATTEMPT_FAILED", "RENEWAL_PAYMENT_RETRY_WINDOW_EXPIRED"],
    "sms_autopay": ["PRODUCTS_AUTOPAY_UPDATED_EVENT"], "sms_renewal_paid": ["RENEWAL_PAYMENT_COMPLETED", "RENEWAL_ORDERED", "RENEWAL_APPLIED"],
    "sms_penalty": ["PENALTY_CREATED", "PENALTY_OVERDUE"], "sms_up_for_renewal": ["RENTAL_PRODUCT_UP_FOR_RENEWAL"]}
SMS_FEATURES = [f"{fam}_{col}" for fam in SMS_FAMILIES for col in ["events", "days_since_last"]]
SMS_FAMILY_OF = {e_: fam for fam, evs in SMS_FAMILIES.items() for e_ in evs}

# ---- Spark reads (replaced in local tests) ----
sms_daily = (spark.table(SMS_EVENTS_TABLE)
             .filter(F.col("name").isin(list(SMS_FAMILY_OF)) & (F.col("created_at") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                     & (F.col("created_at") < d(DATA_END + pd.Timedelta(days=1))))
             .withColumn("user_id", F.expr("CAST(coalesce(CAST(data_userid AS STRING), CAST(data_user_id AS STRING), CAST(data_item_userid AS STRING)) AS BIGINT)"))
             .join(cohort_sdf.select("user_id"), "user_id", "left_semi")
             .withColumn("day", F.to_date(F.from_utc_timestamp("created_at", "Asia/Kolkata")))
             .groupBy("user_id", "name", "day").agg(F.count("*").alias("n"))
             .toPandas())

# ---- pandas from here: days 0..CHURN_DAYS after joining ----
sd_ = sms_daily.assign(day=pd.to_datetime(sms_daily["day"])).merge(k[["user_id", "acquired"]], on="user_id")
sd_["day_n"] = (sd_["day"] - sd_["acquired"]).dt.days
sd_ = sd_[sd_["day_n"].between(0, CHURN_DAYS) & (sd_["day"] <= DATA_END)]
SMS_DAILY = sd_.assign(family=sd_["name"].map(SMS_FAMILY_OF)).groupby(["user_id", "family", "day_n"], as_index=False)["n"].sum()
print(f"order-system events: {len(SMS_DAILY):,} customer-family-days; customers per family: "
      + ", ".join(f"{f_} {n:,}" for f_, n in SMS_DAILY.groupby("family")["user_id"].nunique().items()))

def build_order_system_events(keys):
    """Per (user_id, S): events of each family on days 0..S-1, and days from the last one to S (999 = never)."""
    x = SMS_DAILY.merge(keys, on="user_id")
    x = x[x["day_n"] < x["S"]]
    g = x.groupby(["user_id", "S", "family"])
    out = pd.concat({"events": g["n"].sum(), "days_since_last": (x["S"] - x["day_n"]).groupby([x["user_id"], x["S"], x["family"]]).min()}, axis=1).unstack("family")
    out.columns = [f"{fam}_{col}" for col, fam in out.columns]
    out = out.reindex(index=pd.MultiIndex.from_frame(keys[["user_id", "S"]]), columns=SMS_FEATURES)
    for c_ in SMS_FEATURES:
        out[c_] = out[c_].fillna(NEVER if c_.endswith("days_since_last") else 0)
    return out.astype(int)

OPTIONAL_BLOCKS[SMS_BLOCK] = {"features": SMS_FEATURES, "build": build_order_system_events}
print(f"block '{SMS_BLOCK}' registered: {SMS_FEATURES}")
'''
OLD_BLOCKS = '["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions"]'
NEW_BLOCKS = '["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions", "product mix", "order system events"]'
HORIZON = 'LABEL_TO_HORIZON = False         # v20 option: True = the label is "asks to return any time from S up to day CHURN_DAYS" (per customer, riskiest 10%: 7.6% -> 8.2% precision in the 17-Dec test); False = the 7-day window\n'
WEO_OLD = '    S_ = np.asarray(S_)\n    end_ = np.minimum(S_ + WINDOW - 1, CHURN_DAYS)\n'
WEO_NEW = '    S_ = np.asarray(S_)\n    if globals().get("LABEL_TO_HORIZON", False):                  # v20 option: every window runs to day CHURN_DAYS\n        return np.full(S_.shape, CHURN_DAYS)\n    end_ = np.minimum(S_ + WINDOW - 1, CHURN_DAYS)\n'

def common(nb, oot=False):
    S1 = "#  1. SETTINGS"
    rep(nb, S1, 'VERSION = "v19"', 'VERSION = "v20"')
    rep(nb, S1, "ALL_BLOCK_NAMES = " + OLD_BLOCKS, "ALL_BLOCK_NAMES = " + NEW_BLOCKS)
    rep(nb, S1, "CURRENT_BLOCKS = " + OLD_BLOCKS, "CURRENT_BLOCKS = " + NEW_BLOCKS)
    rep(nb, S1, 'REFERENCE_NAME = "v13"', 'REFERENCE_NAME = "v19"')
    rep(nb, S1, 'REFERENCE_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]', "REFERENCE_BLOCKS = " + OLD_BLOCKS)
    i = idx(nb, S1); s = src(nb, i); j = s.index("\n", s.index("LAST_WINDOW_TO_HORIZON = True")) + 1
    nb["cells"][i]["source"] = (s[:j] + HORIZON + s[j:]).splitlines(True)
    rep(nb, "#  FEATURE TABLE", WEO_OLD, WEO_NEW)
    rep(nb, "#  MODEL HELPERS", '"top 1% precision %", "top 1% recall %", "top 2% precision %", "top 2% recall %"]', '"top 1% precision %", "top 1% recall %", "top 2% precision %", "top 2% recall %",\n           "top 20% precision %", "top 20% recall %"]   # 20%: v20')
    rep(nb, "#  MODEL HELPERS", "for frac in (0.01, 0.02, 0.05, 0.10):", "for frac in (0.01, 0.02, 0.05, 0.10, 0.20):")
    a = idx(nb, "#  OPTIONAL BLOCK: ACCOUNT ACTIONS")
    nb["cells"][a + 1:a + 1] = [code_cell(MIX), code_cell(SMS)]

m = load("model")
CH = ("v20: (1) trained on July-September joiners (ACQ_TO 2026-09-30), scores still reported on July customers only (REPORT_MONTHS); "
      "(2) two new feature blocks: product mix at joining (basket composition and product-type counts) and order-system events "
      "(settlement, renewal overdue / paid, payment failed, autopay changes, penalty); (3) riskiest-20% precision and recall tracked; "
      "(4) optional LABEL_TO_HORIZON setting (off). Strict test 17-Dec-2026 on held-out July customers, gradient boosting, riskiest 10%: "
      "per customer-week 2.66% -> 2.91%, per customer 6.9% -> 7.6%, PR-AUC 0.079 -> 0.107. Reference = v19.")
s = src(m, 1); a_ = s.index("CHANGE = ("); b_ = s.index("\n\n", a_); m["cells"][1]["source"] = (s[:a_] + 'CHANGE = ("' + CH + '")' + s[b_:]).splitlines(True)
rep(m, "#  1. SETTINGS", 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-07-31"', 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-09-30"')
rep(m, "#  1. SETTINGS", "Use \"2026-08-31\" as ACQ_TO to add August (v13 - v17 used July + August)\n",
    "Use \"2026-08-31\" as ACQ_TO to add August (v13 - v17 used July + August)\nREPORT_MONTHS = [\"2026-07\"]       # v20: train on every month above, but print and log scores on these joining months only (empty = all months)\n")
common(m)
R = "#  4. RESULTS"
rep(m, R, 'data = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)\n',
    'data = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)\n'
    'rep = (data["acquired"].dt.strftime("%Y-%m").isin(REPORT_MONTHS) if REPORT_MONTHS else pd.Series(True, index=data.index)).to_numpy()   # v20: rows the scores are reported on; training uses every month\n')
rep(m, R, '**scores(p_[te], y[te], sday[te])})', '**scores(p_[te & rep], y[te & rep], sday[te & rep])})')
rep(m, R, '**scores(oof[te], y[te], sday[te])})', '**scores(oof[te & rep], y[te & rep], sday[te & rep])})')
rep(m, R, 'f"accuracy of always saying \'no churn\' {100 * (1 - y.mean()):.2f}%\\n")',
    'f"accuracy of always saying \'no churn\' {100 * (1 - y.mean()):.2f}%")\nprint(f"scores below are on joining months {REPORT_MONTHS or \'all\'}: {int(rep.sum()):,} rows, {int(y[rep].sum()):,} churners (training used all {len(data):,} rows)\\n")')
rep(m, R, 'for s_ in sorted(set(sday)) for m_ in [sday == s_]]', 'for s_ in sorted(set(sday)) for m_ in [(sday == s_) & rep]]')
rep(m, R, 'p_cur = pd.Series(OOF[("current", BEST)])', 'p_cur = pd.Series(OOF[("current", BEST)]).where(pd.Series(rep))      # v20: only report-month rows are called')
rep(m, R, '* pd.Series(sday).map(pd.Series(sday).value_counts())).to_numpy()', '* pd.Series(sday).map(pd.Series(sday[rep]).value_counts())).to_numpy()')
rep(m, R, '          & (ch_["acquired"] + pd.to_timedelta(ch_["decision_day_n"] + WINDOW - 1 + LABEL_BUFFER_DAYS, unit="D") <= DATA_END)]\n',
    '          & (ch_["acquired"] + pd.to_timedelta(ch_["decision_day_n"] + WINDOW - 1 + LABEL_BUFFER_DAYS, unit="D") <= DATA_END)]\n'
    'if REPORT_MONTHS:\n    ch_ = ch_[pd.to_datetime(ch_["acquired"]).dt.strftime("%Y-%m").isin(REPORT_MONTHS)]\n')
rep(m, R, '"calls per customer": round(flag_.sum() / data["user_id"].nunique(), 3)', '"calls per customer": round(flag_.sum() / data.loc[rep, "user_id"].nunique(), 3)')
M = "#  MLFLOW: log this run"
rep(m, M, '"12_precision_top1": "top 1% precision %", "13_recall_top1": "top 1% recall %"}', '"12_precision_top1": "top 1% precision %", "13_recall_top1": "top 1% recall %",\n            "14_precision_top20": "top 20% precision %", "15_recall_top20": "top 20% recall %"}')
rep(m, M, '"alert_share_by_day": str(ALERT_SHARE_BY_DAY)})', '"alert_share_by_day": str(ALERT_SHARE_BY_DAY),\n                               "report_months": ", ".join(REPORT_MONTHS) or "all", "label_to_horizon": LABEL_TO_HORIZON})')
json.dump(m, open("out51/churn_45d_model.ipynb", "w"), indent=1)

o = load("oot_test"); common(o, oot=True)
json.dump(o, open("out51/churn_45d_oot_test.ipynb", "w"), indent=1)
h = load("history"); t = src(h, 2); k_ = t.index("| v19 | 14-Dec |"); e_ = t.index("\n", k_)
row = ("\n| v20 | 17-Dec | **Trained on July-September joiners, scores reported on July only** (`ACQ_TO` 2026-09-30, `REPORT_MONTHS`), **two new blocks**: "
       "product mix at joining and order-system events; riskiest-20% precision/recall tracked; optional `LABEL_TO_HORIZON` (off). Strict test 17-Dec (held-out July "
       "customers, 12 folds, riskiest 10%): per customer-week 2.66% -> 2.91%, per customer 6.9% -> 7.6%, recall 51.6% -> 56.4%, PR-AUC 0.079 -> 0.107; "
       "out of time (train Jul+Aug, test Sep) better. Not adopted: GB tuning, LR+GB blend, address/ACM screens, add-on/payment pages, per-day cut and 14-day no-repeat rule (lower precision) | gradient boosting | see the MLflow run `v20 \\| 7-day window` | – | – | – | – |")
h["cells"][2]["source"] = (t[:e_] + row + t[e_:]).splitlines(True)
json.dump(h, open("out51/churn_45d_history.ipynb", "w"), indent=1)
shutil.copy("out50/churn_45d_checks.ipynb", "out51/churn_45d_checks.ipynb"); print("built out51")
