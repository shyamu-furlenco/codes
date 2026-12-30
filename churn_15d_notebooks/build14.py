"""v14: + 'account actions' block (8 features) and precision / recall for the riskiest 1% and 2% (one cutoff). Source = live14 export."""
import json, copy, os
os.makedirs("out14", exist_ok=True)
def load(n): return json.load(open(f"live14/churn_15d_{n}.ipynb"))
def src(c): return "".join(c["source"])
def setsrc(c, s): c["source"] = s.splitlines(keepends=True)
def rep(c, old, new, count=1):
    s = src(c); assert s.count(old) == count, (old[:80], s.count(old)); setsrc(c, s.replace(old, new))
def cell_with(nb, key):
    idx = [i for i, c in enumerate(nb["cells"]) if key in src(c)]; assert len(idx) == 1, (key, idx); return idx[0]

# ===================================================== model =====================================================
m = load("model")
s = m["cells"][cell_with(m, "#  1. SETTINGS")]
rep(s, 'VERSION = "v13"\nCHANGE = "Trained on July + August 2026 joiners (was August only); same features and scoring days"',
    'VERSION = "v14"\nCHANGE = ("+ account actions block (renewal commitment, bundle break, buy-out pricing, autopay switched off: 8 features); "\n'
    '          "metrics now also show precision / recall for the riskiest 1% and 2%")')
rep(s, 'ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]\n'
       'CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]',
    'ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions"]\n'
    'CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions"]')
rep(s, 'REFERENCE_NAME = "v7.1"\nREFERENCE_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders"]',
    'REFERENCE_NAME = "v13"\nREFERENCE_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]')

app_i = cell_with(m, "#  OPTIONAL BLOCK: APP BEHAVIOUR")
ACC = '''# =============================================================================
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
'''
new = copy.deepcopy(m["cells"][app_i]); new["outputs"] = []; new["execution_count"] = None; setsrc(new, ACC)
new.get("metadata", {}).pop("application/vnd.databricks.v1+cell", None)
m["cells"].insert(app_i + 1, new)

h = m["cells"][cell_with(m, "#  MODEL HELPERS")]
rep(h, '#    top_k       : flag the riskiest frac of rows: precision, recall, lift, accuracy',
       '#    top_k       : flag the riskiest frac of rows (one cutoff over all scoring days): precision, recall, lift, accuracy')
rep(h, 'METRICS = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 5% accuracy %",\n'
       '           "top 10% precision %", "top 10% recall %", "top 10% accuracy %"]',
    'METRICS = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 5% accuracy %",\n'
    '           "top 10% precision %", "top 10% recall %", "top 10% accuracy %",\n'
    '           "top 1% precision %", "top 1% recall %", "top 2% precision %", "top 2% recall %"]   # 1% / 2%: v14 (precision focus)')
rep(h, '    for frac in (0.05, 0.10):', '    for frac in (0.01, 0.02, 0.05, 0.10):')

r = m["cells"][cell_with(m, "#  4. RESULTS")]
rep(r, '#    metrics : PR-AUC, within-day PR-AUC, ROC-AUC, and precision / recall / accuracy with the riskiest 5% and 10% flagged',
       '#    metrics : PR-AUC, within-day PR-AUC, ROC-AUC, and precision / recall / accuracy with the riskiest 5% and 10% flagged;\n'
       '#              precision / recall with the riskiest 1% and 2% flagged (v14). One cutoff over all scoring days: the riskiest\n'
       '#              rows of the whole table, so most calls go to customers near the end of the lock-in')
rep(r, 'print(f"\\nCurrent model ({BEST}) by scoring day, out-of-fold:")',
       'op_ = FOURFOLD.loc[("current", BEST)]\n'
       'print(f"\\nOPERATING POINT ({BEST}, 4-fold): call the riskiest 1% -> precision {op_[\'top 1% precision %\']:.1f}%, "\n'
       '      f"recall {op_[\'top 1% recall %\']:.1f}% | riskiest 2% -> {op_[\'top 2% precision %\']:.1f}%, {op_[\'top 2% recall %\']:.1f}% | "\n'
       '      f"riskiest 5% -> {op_[\'top 5% precision %\']:.1f}%, {op_[\'top 5% recall %\']:.1f}%")\n'
       'print(f"\\nCurrent model ({BEST}) by scoring day, out-of-fold:")')

ml = m["cells"][cell_with(m, "#  MLFLOW: log this run")]
rep(ml, '#    11 metrics only, numbered so they show in this order (current model, best model type, 4-fold):\n'
        '#      1_pr_auc  2_roc_auc  3_within_day_pr_auc  4_precision_top10  5_recall_top10  6_accuracy_top10\n'
        '#      7_precision_top5  8_recall_top5  9_accuracy_top5   (precision / recall / accuracy in %, riskiest 10% / 5% flagged)',
    '#    15 metrics, numbered so they show in this order (current model, best model type, 4-fold):\n'
    '#      1_pr_auc  2_roc_auc  3_within_day_pr_auc  4_precision_top10  5_recall_top10  6_accuracy_top10\n'
    '#      7_precision_top5  8_recall_top5  9_accuracy_top5   (precision / recall / accuracy in %, riskiest 10% / 5% flagged)\n'
    '#      10_precision_top2  11_recall_top2  12_precision_top1  13_recall_top1   (riskiest 2% / 1%, from v14)')
rep(ml, '"7_precision_top5": "top 5% precision %", "8_recall_top5": "top 5% recall %", "9_accuracy_top5": "top 5% accuracy %"}',
        '"7_precision_top5": "top 5% precision %", "8_recall_top5": "top 5% recall %", "9_accuracy_top5": "top 5% accuracy %",\n'
        '            "10_precision_top2": "top 2% precision %", "11_recall_top2": "top 2% recall %",\n'
        '            "12_precision_top1": "top 1% precision %", "13_recall_top1": "top 1% recall %"}')
rep(ml, '#      no_harm_pass             = 1 if the best model is equal or better than the previous version on all 9 metrics',
        '#      no_harm_pass             = 1 if the best model is equal or better than the previous version on all 13 metrics')
rep(ml, 'f"MLflow: \'{VERSION} | data to {DATA_END:%d-%b-%Y}\' logged to {MLFLOW_EXPERIMENT} with 11 metrics "',
        'f"MLflow: \'{VERSION} | data to {DATA_END:%d-%b-%Y}\' logged to {MLFLOW_EXPERIMENT} with {len(HEADLINE) + 2} metrics "')

ch = m["cells"][cell_with(m, "#  SUMMARY CHART")]
rep(ch, 'panels = [("PR-AUC", 1), ("ROC-AUC", 1), ("top 10% precision %", 0.01), ("top 10% recall %", 0.01), ("top 10% accuracy %", 0.01)]\n'
        'fig, axes = plt.subplots(1, len(panels), figsize=(18, 4.2), facecolor=SURFACE)',
        'panels = [("PR-AUC", 1), ("ROC-AUC", 1), ("top 1% precision %", 0.01), ("top 2% precision %", 0.01), ("top 2% recall %", 0.01),\n'
        '          ("top 10% precision %", 0.01), ("top 10% recall %", 0.01)]\n'
        'fig, axes = plt.subplots(1, len(panels), figsize=(22, 4.2), facecolor=SURFACE)')

md0 = m["cells"][0]
rep(md0, 'on all 9 metrics, the no-harm check', 'on all 13 metrics, the no-harm check')
rep(md0, '11 numbers per run', '15 numbers per run from v14')
md2 = m["cells"][cell_with(m, "## 2. Data and features")]
rep(md2, '| App behaviour | autopay / renewal pages, tenure extension, shopping |',
         '| App behaviour | autopay / renewal pages, tenure extension, shopping |\n'
         '| Account actions | renewal commitment, bundle break, buy-out pricing, autopay switched off (v14) |')
md14 = m["cells"][cell_with(m, "## 4. Results")]
rep(md14, '4-fold (each customer group held out once), all 9 metrics,',
          '4-fold (each customer group held out once), all 13 metrics (from v14 also precision / recall when calling only the riskiest\n'
          '1% or 2%: the precision-focused operating point, printed as OPERATING POINT),')
json.dump(m, open("out14/churn_15d_model.ipynb", "w"), indent=1)

# ===================================================== checks (unchanged) ===================================================
json.dump(load("checks"), open("out14/churn_15d_checks.ipynb", "w"), indent=1)

# ===================================================== history =====================================================
hs = load("history")
c1 = hs["cells"][1]
rep(c1, '#    1_pr_auc .. 9_accuracy_top5 : the current model (best model type), 4-fold; precision / recall / accuracy in %',
        '#    1_pr_auc .. 9_accuracy_top5 : the current model (best model type), 4-fold; precision / recall / accuracy in %\n'
        '#    10_precision_top2 .. 13_recall_top1 : precision / recall calling only the riskiest 2% / 1% (from v14; blank before)')
rep(c1, 'panels = [("1_pr_auc", "PR-AUC"), ("2_roc_auc", "ROC-AUC"), ("4_precision_top10", "precision, top 10% (%)"),\n'
        '          ("5_recall_top10", "recall, top 10% (%)"), ("6_accuracy_top10", "accuracy, top 10% (%)")]',
        'panels = [("1_pr_auc", "PR-AUC"), ("2_roc_auc", "ROC-AUC"), ("4_precision_top10", "precision, top 10% (%)"),\n'
        '          ("5_recall_top10", "recall, top 10% (%)"), ("10_precision_top2", "precision, top 2% (%, from v14)")]')
rep(hs["cells"][0], "the 11 numbers MLflow keeps for each run", "the numbers MLflow keeps for each run (11 up to v13, 15 from v14)")
c2 = hs["cells"][2]; s2 = src(c2).rstrip("\n")
s2 += ('\n| test | 02-Dec | **Precision focus: how the call list is cut** (no model change, v13 scores). One cutoff over all scoring days instead of '
       'the riskiest x% of each day | gradient boosting | – | – | – | – | Top 10% per day 11.5% precision → **one cutoff, riskiest 2%: 31.7% '
       '(recall 23.4%); riskiest 1%: 40.1% (recall 14.8%)**; out-of-time (train July, test August) 24.0% / 31.6%. One cutoff beats per-day '
       'cutting at the same number of calls (higher precision AND recall): per-day cutting forces calls onto day-14/21 customers who rarely '
       'leave. Averaging logistic regression and gradient boosting adds nothing |\n'
       '| test | 02-Dec | 10 behaviour groups from the churner-vs-stayer comparison (FAQ / dispute, buy-out pricing, renewal offers, bundle break, '
       'autopay switched off, refunds list, renewal tenure / summary, autopay accepted, plan merge, care add-on), strict 12-fold test judged on '
       'precision of the riskiest 2% (one cutoff) | – | – | – | – | – | Alone, only bundle break passes; FAQ / dispute, renewal offers, refunds, '
       'autopay accepted, plan merge and care add-on add nothing. As of the scoring day they are rare (buy-out pricing in 2.9% of churn rows) '
       'and overlap with the return flow. Together they help by **removing false alarms**: return-flow customers who are also renewing, '
       'pricing a buy-out or splitting a bundle (only 16% leave in 15 days) drop out of the top list; those with autopay switched off come in. '
       'The best 4 groups (8 features) do as well as all 10 (20 features) → v14 |\n'
       '| **v14** | 02-Dec | **+ account actions block** (8 features): renewal commitment, bundle break, buy-out pricing, autopay switched off. '
       '**Metrics now include precision / recall for the riskiest 1% and 2%** (one cutoff) | gradient boosting | local 0.208 (v13 0.200) | '
       'local 0.804 | local 20.8% | local 13.9% | Local run of this notebook (July + August joiners, data to 30-Nov, 4-fold): all 13 checks '
       'PASS; **riskiest 2% precision 31.6% → 32.4%, riskiest 1% 40.0% → 40.8%**, top 10% recall 50.3% → 51.1%; every metric equal or '
       'better, PR-AUC better on 4 / 4 folds for both models. Strict 12-fold test: better on 11 / 12 (gradient boosting) and 12 / 12 '
       '(logistic regression) folds; out-of-time riskiest 2% 24.0% → 25.3%. Replace with the live run\'s numbers after the first Databricks run |')
setsrc(c2, s2 + "\n")
c3 = hs["cells"][3]
rep(c3, 'Each group of extra features (service requests, days since joining, checkout facts, upsell orders, app behaviour) is built',
        'Each group of extra features (service requests, days since joining, checkout facts, upsell orders, app behaviour, account\nactions) is built')
c6 = hs["cells"][6]; s6 = src(c6)
assert "## Feature dictionary: every column the model uses (29 features, v12.1)" in s6
s6 = s6.replace("## Feature dictionary: every column the model uses (29 features, v12.1)", "## Feature dictionary: every column the model uses (37 features, v14)")
s6 = s6.rstrip("\n") + '''

### Account actions (MoEngage app events, v14)
Each family gives two features: `<family>_events` = how many of its events happened on days 0..S-1 (and were exported before S), and
`<family>_days_since_last` = S minus the last day with one of them (999 = never).
| Family | Events counted | Why it matters |
|---|---|---|
| `renewal_commit` | Renewal Tenure Selected, Products Selected for Renewal, Renewal Summary Page Opened | looking at renewing: lowers risk, even for customers who also visited the return pages |
| `bundle_break` | bundle_break_sheet_shown, bundle_break_confirmed, bundle_break_abandoned | splitting a bundle usually means a partial return, not a full exit within 15 days |
| `buyout_pricing` | TTO Product Selection Loaded, TTO Product Selected, TTO Offers and Discounts Page Opened / Applied, TTO Proceed to Checkout | pricing a buy-out (keeping the item) rather than returning everything |
| `autopay_off` | ACM End Mandate status screen loaded, Autopay Renewals KM bottom sheet - Switch to manual payments | switching autopay off: raises risk |
'''
setsrc(c6, s6)
json.dump(hs, open("out14/churn_15d_history.ipynb", "w"), indent=1)
print("built out14:", [len(json.load(open(f"out14/churn_15d_{n}.ipynb"))["cells"]) for n in ["model", "checks", "history"]])
