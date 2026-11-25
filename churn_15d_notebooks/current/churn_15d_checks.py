# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_checks: deep checks and analysis (optional)
# MAGIC Run this when you add or remove features, or about once a month; routine runs only need `churn_15d_model`. It first runs
# MAGIC `churn_15d_model` without logging to MLflow, then shows:
# MAGIC 1. **Feature groups:** churn in the next 15 days by each feature group.
# MAGIC 2. **Event screen:** which app events separate churners from non-churners (to find new features).
# MAGIC 3. **Every block alone and together**, and each block's value on top of all the others.
# MAGIC 4. **Selection check:** the block choices re-made inside each fold, so the 4-fold gains are not flattered.
# MAGIC 5. **Out-of-time check:** a model frozen on one cohort, tested on a later one.
# MAGIC 6. **Charts, scorecard, feature weights.**
# MAGIC 7. **One-off findings:** churners and return events before their request, and the return-flow funnel.

# COMMAND ----------

LOG_RUN = False                 # runs started from this notebook are not logged to MLflow

# COMMAND ----------

# MAGIC %run ./churn_15d_model

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Feature groups: churn in the next 15 days by each group
# MAGIC Rows with a final label. Shows what each feature group says on its own; the model results come from `churn_15d_model`.

# COMMAND ----------

# =============================================================================
#  FEATURE GROUPS: churn in the next 15 days by each feature group (rows with a final label)
# =============================================================================
def view_service_requests(lab):
    """Churn in the next 15 days: return-flow recency (rows) x concern submitted before S (columns)."""
    rec = lab["return_flow_recency_bucket"]
    has = np.where(lab["concern_submitted"] > 0, "concern before S", "no concern")
    t = lab.groupby([rec, has])["churn_next15"].agg(["size", "mean"]).unstack()
    t.columns = [f"{b}: {'rows' if a == 'size' else 'churn %'}" for a, b in t.columns]
    t[[c_ for c_ in t if "churn %" in c_]] = (100 * t[[c_ for c_ in t if "churn %" in c_]]).round(1)
    return t.reindex(REC_LABELS)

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

def view_upsell_orders(lab):
    """Churn in the next 15 days by live upsell orders before S."""
    b = pd.cut(lab["upsell_orders_before_S"], [-1, 0, 1, 1e9], labels=["0", "1", "2+"])
    t = lab.groupby(b, observed=True)["churn_next15"].agg(rows="size", churn_rate_pct="mean")
    t["churn_rate_pct"] = (100 * t["churn_rate_pct"]).round(2)
    t.index.name = "live upsell orders before S"
    return t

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

# each feature block's own view (rows with a final label)
for block, view_ in [("service requests", view_service_requests), ("checkout facts", view_checkout_facts),
                     ("upsell orders", view_upsell_orders), ("app behaviour", view_app_behaviour)]:
    print(f"\n[{block}] churn in the next 15 days:")
    print(view_(lab).to_string())

# dues circular check: dues days that are also return-flow days
dd = ev.loc[ev["family"] == "dues", ["user_id", "day_n"]]
rf = ev.loc[ev["family"] == "return flow", ["user_id", "day_n"]].assign(rf=1)
same = dd.merge(rf, on=["user_id", "day_n"], how="left")["rf"].notna().mean()
print(f"\ndues check: {same:.0%} of dues days also have a return-flow event on the same day "
      f"(high = dues partly reflects customers already leaving; the model is run with and without dues)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Event screen: which app events separate churners from non-churners
# MAGIC For every MoEngage event (about 320), the cell below compares the **15-day churn rate of rows where the customer did the
# MAGIC event before the scoring day** with rows where they did not. It is done separately for customers who **had** and **had not**
# MAGIC used the return pages before the scoring day: among the second group the model has the least signal (about a third of
# MAGIC churners), so new events that work there help recall the most.
# MAGIC
# MAGIC How to read it: **lift** = churn rate with the event ÷ churn rate without it (above 1 = more churn). **z** = how far the
# MAGIC difference is from chance (above 3 or below -3 is unlikely to be luck). **in model** says whether the event is used, was
# MAGIC tested and left out, or is untested.
# MAGIC
# MAGIC **Findings (20-Nov-2026, data to 19-Nov):**
# MAGIC * The screen is only a shortlist: many events differ between churners and non-churners because they repeat what the
# MAGIC   model already knows (return steps, upsell orders, service requests) or because they follow the calendar (SMS Sent).
# MAGIC * Each shortlisted family was added on top of v7.1 and kept only if the **within-day PR-AUC** rose on the 4-fold test:
# MAGIC
# MAGIC | Family | Within-day PR-AUC gain (logistic regression / gradient boosting) | Kept? |
# MAGIC |---|---|---|
# MAGIC | Autopay / renewal pages | +0.005 / +0.005 (4/4 and 3/4 folds) | **yes** |
# MAGIC | Tenure extension | +0.006 / +0.003 | **yes** |
# MAGIC | Shopping (cart, variant, offers, order placed) | +0.004 / +0.004 | **yes** |
# MAGIC | Product-issue pages | +0.001 / -0.000 | no: service requests already cover them |
# MAGIC | UNLMTD subscription or browsing pages | about 0 | no: too few customers |
# MAGIC | App opens, app-review prompt | about 0 or negative | no |
# MAGIC | SMS Sent | pooled +0.008 but within-day -0.002 (0/4 folds) | no: follows the tenure calendar |
# MAGIC | **All three kept families together** | **gradient boosting 0.137 → 0.151, logistic regression 0.136 → 0.147, 4/4 folds, no metric worse** | **added as the app-behaviour block (v8)** |

# COMMAND ----------

# =============================================================================
#  EVENT SCREEN: churners vs non-churners on every MoEngage event, BEFORE the scoring day (run the feature cell first)
#    rows    : FEATURE_TABLE rows with a final label (customer x scoring day S)
#    done    : the customer fired the event at least once on days 0..S-1 after joining (IST days) AND it was exported before
#              S: first_day = first day on which the event was both done and exported (v10)
#    split   : customers who had used the return pages before S vs those who had not
#    columns : rows with the event, churn % with / without it, lift = ratio, z = two-proportion z-score
#    filter  : events done on fewer than SCREEN_MIN_ROWS rows (or not done on fewer) are left out as too noisy
#    in model: return flow / dues / app behaviour = used; "tested, no gain" = tried on 20-Nov and left out
#  This is a shortlist, not proof: an event family enters the model only if it also raises the within-day PR-AUC.
# =============================================================================
SCREEN_MIN_ROWS, SCREEN_TOP = 300, 20
first_seen = (spark.table(MOE_EVENTS)
              .select("moengage_user_id", "event", "event_timestamp", "export_day")
              .filter((F.col("export_day") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                      & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))))
              .join(moe_users, "moengage_user_id")
              .join(cohort_sdf, "user_id")
              .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
              .withColumn("day_n", F.datediff("day", "acquired"))
              .withColumn("avail_n", F.datediff(F.to_date("export_day"), "acquired"))
              .filter(F.col("day_n").between(0, CHURN_DAYS) & (F.col("day") <= d(DATA_END)))
              .groupBy("user_id", "event").agg(F.min(F.greatest("day_n", "avail_n")).alias("first_day"))
              .toPandas())

# ---- pandas from here ----
lab_s = FEATURE_TABLE.loc[FEATURE_TABLE["label_final"], ["user_id", "scoring_day", "churn_next15", "return_flow_events"]]
lab_s = lab_s.assign(group=np.where(lab_s["return_flow_events"] > 0, "used return pages before S", "no return-page use before S"))
done = first_seen.merge(lab_s[["user_id", "scoring_day"]], on="user_id")
done = done.loc[done["first_day"] < done["scoring_day"], ["user_id", "scoring_day", "event"]]
x = done.merge(lab_s, on=["user_id", "scoring_day"])
w = x.groupby(["group", "event"])["churn_next15"].agg(rows_with="size", churn_with="sum").reset_index()
tot = lab_s.groupby("group")["churn_next15"].agg(rows="size", churners="sum")
w = w.join(tot, on="group")
w["rows_without"], w["churn_without"] = w["rows"] - w["rows_with"], w["churners"] - w["churn_with"]
w = w[(w["rows_with"] >= SCREEN_MIN_ROWS) & (w["rows_without"] >= SCREEN_MIN_ROWS)].copy()
p1, p0 = w["churn_with"] / w["rows_with"], w["churn_without"] / w["rows_without"]
w["churn % with"], w["churn % without"], w["lift"] = 100 * p1, 100 * p0, p1 / p0
w["z"] = (p1 - p0) / np.sqrt(p1 * (1 - p1) / w["rows_with"] + p0 * (1 - p0) / w["rows_without"])
w["share of rows %"] = 100 * w["rows_with"] / w["rows"]

IN_MODEL = {e_: "return flow" for e_ in FEATURE_FAMILIES["return flow"]} | {e_: "dues" for e_ in FEATURE_FAMILIES["dues"]}
IN_MODEL |= {e_: "return depth" for e_ in STEP_OF if e_ not in IN_MODEL}
if "APP_FAMILIES" in globals():
    IN_MODEL |= {e_: f"app behaviour: {fam}" for fam, evs in APP_FAMILIES.items() for e_ in evs}
NO_GAIN = ["PCID Info Collection Survey", "Track Product Issue", "Product Issue Reported", "Raise a Query", "Complaint Details",
           "Gratification Confirmation", "UNLMTD", "App Review Collection", "SMS Sent", "App/Site Opened"]
w["in model"] = [IN_MODEL.get(e_, "tested, no gain" if any(e_.startswith(n) for n in NO_GAIN) else "") for e_ in w["event"]]
SCREEN = w[["group", "event", "rows_with", "share of rows %", "churn % with", "churn % without", "lift", "z", "in model"]].round(2)

print("Rows (customer x scoring day) and churn in the next 15 days per group:")
print(tot.assign(churn_pct=(100 * tot["churners"] / tot["rows"]).round(2)).to_string())
for grp in ["no return-page use before S", "used return pages before S"]:
    t = SCREEN[SCREEN["group"] == grp].drop(columns="group")
    t = t.reindex(t["z"].abs().sort_values(ascending=False).index).head(SCREEN_TOP)
    print(f"\n=== {grp}: top {SCREEN_TOP} events by |z| (lift > 1 = more churn, < 1 = less churn) ===")
    print(t.to_string(index=False))
print(f"\nSCREEN holds all {SCREEN['event'].nunique()} events that passed the size filter; display(SCREEN) to browse them.")

# COMMAND ----------

# =============================================================================
#  MODELS: will the customer place the churning request in the next 15 days? (run the feature cell first)
#    data    : FEATURE_TABLE rows with a final label
#    split   : customers with user_id % 4 == 0 are held out (by customer: no customer is in both train and test)
#    models  : logistic regression (log-scaled inputs) and gradient boosting, on three feature sets:
#              baseline (return flow + dues: count and days since last), + return depth, + return depth without dues
#              + one set per optional block: "+ return depth + <block>" (every block is always built)
#    4-fold  : the same comparison on all 4 customer folds (user_id % 4 = 0..3), so one noisy split cannot decide it
#              + "+ return depth + all blocks" when more than one block is on (the full model)
#              + "all blocks without <block>" for each block: full model minus one block, so each block's value is measured
#                on top of all the others (this is how a new version is compared with the previous one)
#    metrics : PR-AUC vs the base rate (random = base rate), ROC-AUC, and precision / recall / lift in the top 5% and 10%
#              of rows; ties in the score are broken at random so row order cannot fake lift
#              within-day PR-AUC = PR-AUC computed inside each scoring day, then averaged. Churn rises from 1% on day 15 to
#              8% on day 75, so a feature that only tells the model the day lifts the pooled PR-AUC but NOT this number.
#              A block counts as a real gain only if the within-day PR-AUC rises too
#              precision / recall / accuracy at k% = flag the riskiest k% of rows as churners, then: precision = share of
#              flagged rows that churn, recall = share of all churners that are flagged, accuracy = share of ALL rows judged
#              right. With only ~2.7% churners, "nobody churns" is ~97% accurate, so accuracy is printed next to that baseline
#              and is only useful to compare versions. At a fixed k the three move together (same flagged list)
#    no-harm : the full model is compared with "+ return depth + service requests" (v6) on every 4-fold metric
# =============================================================================
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42
data = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)
is_test = (data["user_id"] % 4 == 0).to_numpy()
assert not set(data.loc[is_test, "user_id"]) & set(data.loc[~is_test, "user_id"])
y = data["churn_next15"].to_numpy()
sday = data["scoring_day"].to_numpy()
FEATURE_SETS = {"baseline": FEATURES, "+ return depth": FEATURES + DEPTH_FEATURES,
                "+ return depth, without dues": [c for c in FEATURES + DEPTH_FEATURES if not c.startswith("dues_")]}
for block, cols in OPTIONAL_FEATURES.items():
    FEATURE_SETS[f"+ return depth + {block}"] = FEATURES + DEPTH_FEATURES + cols
if len(OPTIONAL_FEATURES) > 1:
    FEATURE_SETS["+ return depth + all blocks"] = FEATURES + DEPTH_FEATURES + ALL_OPTIONAL
    for block, cols in OPTIONAL_FEATURES.items():
        FEATURE_SETS[f"all blocks without {block}"] = FEATURES + DEPTH_FEATURES + [c_ for c_ in ALL_OPTIONAL if c_ not in cols]


# prep, top_k, within_day and MODELS come from the model-helpers cell of churn_15d_model

rows, SCORES, FITTED = [], {}, {}
for set_name, cols in FEATURE_SETS.items():
    X = prep(data, cols)
    for m_name, make in MODELS.items():
        model = make().fit(X[~is_test], y[~is_test])
        p = model.predict_proba(X[is_test])[:, 1]
        SCORES[(set_name, m_name)], FITTED[(set_name, m_name)] = p, (model, cols)
        yt = y[is_test]
        r = {"features": set_name, "model": m_name, "test rows": int(is_test.sum()), "test churners": int(yt.sum()),
             "base rate %": 100 * yt.mean(), "PR-AUC": average_precision_score(yt, p), "ROC-AUC": roc_auc_score(yt, p),
             "within-day PR-AUC": within_day(p, yt, sday[is_test])}
        r["PR-AUC lift"] = r["PR-AUC"] / yt.mean()
        for frac in (0.05, 0.10):
            prec, rec, lift, acc = top_k(p, yt, frac)
            r[f"top {frac:.0%} precision %"], r[f"top {frac:.0%} recall %"], r[f"top {frac:.0%} lift"] = 100 * prec, 100 * rec, lift
            r[f"top {frac:.0%} accuracy %"] = 100 * acc
        rows.append(r)
RESULTS = pd.DataFrame(rows).set_index(["features", "model"]).round(3)
assert (RESULTS["PR-AUC"] < 0.9).all(), "PR-AUC suspiciously high: check for leakage"
print(f"Held-out customers: churn request in the next 15 days. Accuracy of always saying 'no churn': {100 * (1 - y[is_test].mean()):.2f}%")
print(RESULTS.to_string())

# ---- 4-fold check: every customer fold is held out once; mean and spread across folds ----
fold = (data["user_id"] % 4).to_numpy()
cv, OOF = [], {}                             # OOF: every row scored by the fold model that did not see it (v10)
for set_name, cols in FEATURE_SETS.items():
    X = prep(data, cols)
    for m_name, make in MODELS.items():
        for f_ in range(4):
            te = fold == f_
            p = make().fit(X[~te], y[~te]).predict_proba(X[te])[:, 1]
            OOF.setdefault((set_name, m_name), np.zeros(len(y)))[te] = p
            row_ = {"features": set_name, "model": m_name, "fold": f_, "PR-AUC": average_precision_score(y[te], p),
                    "ROC-AUC": roc_auc_score(y[te], p), "within-day PR-AUC": within_day(p, y[te], sday[te])}
            for frac in (0.05, 0.10):
                prec, rec, _, acc = top_k(p, y[te], frac)
                row_ |= {f"top {frac:.0%} precision %": 100 * prec, f"top {frac:.0%} recall %": 100 * rec,
                         f"top {frac:.0%} accuracy %": 100 * acc}
            cv.append(row_)
CV = pd.DataFrame(cv)
CV_METRICS = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 5% accuracy %",
              "top 10% precision %", "top 10% recall %", "top 10% accuracy %"]
CV_SUMMARY = CV.groupby(["features", "model"], sort=False)[CV_METRICS].agg(["mean", "min", "max"]).round(3)
gain = CV.pivot_table(index=["model", "fold"], columns="features", values="PR-AUC")
gain = (gain["+ return depth"] - gain["baseline"]).groupby("model")
print(f"\n4-fold check (each customer fold held out once): mean, min and max across folds. "
      f"Accuracy of always saying 'no churn': {100 * (1 - y.mean()):.2f}%")
print(CV_SUMMARY.to_string())
print("PR-AUC gain from return depth, folds where it helps: "
      + ", ".join(f"{m} {int((g > 0).sum())}/4 (mean {g.mean():+.3f})" for m, g in gain))
piv = CV.pivot_table(index=["model", "fold"], columns="features", values="PR-AUC")
piv_wd = CV.pivot_table(index=["model", "fold"], columns="features", values="within-day PR-AUC")
for block in OPTIONAL_FEATURES:
    g_b = (piv[f"+ return depth + {block}"] - piv["+ return depth"]).groupby("model")
    g_w = (piv_wd[f"+ return depth + {block}"] - piv_wd["+ return depth"]).groupby("model")
    print(f"'{block}' block vs + return depth: PR-AUC " + ", ".join(f"{m} {int((g > 0).sum())}/4 folds ({g.mean():+.3f})" for m, g in g_b)
          + " | within-day " + ", ".join(f"{m} {g.mean():+.3f}" for m, g in g_w))

# ---- value of each block on top of all the others: all blocks minus "all blocks without <block>", per fold ----
if "+ return depth + all blocks" in FEATURE_SETS:
    cvf = CV.set_index(["features", "model", "fold"])[CV_METRICS]
    rows_ = []
    for block in OPTIONAL_FEATURES:
        for m_name in MODELS:
            dd = cvf.loc[("+ return depth + all blocks", m_name)] - cvf.loc[(f"all blocks without {block}", m_name)]
            rows_.append({"block": block, "model": m_name, **dd.mean().round(4).to_dict(),
                          "folds better (within-day)": f"{int((dd['within-day PR-AUC'] > 0).sum())}/4",
                          "every metric >= 0": bool((dd.mean() >= 0).all())})
    BLOCK_VALUE = pd.DataFrame(rows_).set_index(["block", "model"])
    print("\nVALUE OF EACH BLOCK ON TOP OF ALL THE OTHERS (4-fold means: all blocks minus all blocks without it)")
    print(BLOCK_VALUE.to_string())

# ---- no-harm check: the full model vs v6 (+ return depth + service requests) on every 4-fold metric ----
FULL = "+ return depth + all blocks" if "+ return depth + all blocks" in FEATURE_SETS else list(FEATURE_SETS)[-1]
REF = "+ return depth + service requests" if "+ return depth + service requests" in FEATURE_SETS else "+ return depth"
cvm = CV.groupby(["features", "model"])[CV_METRICS].mean()
NO_HARM = (cvm.xs(FULL) - cvm.xs(REF)).round(3)
print(f"\nNO-HARM CHECK, 4-fold means: '{FULL}' minus '{REF}' (every number should be >= 0)")
print(NO_HARM.to_string())
worse = [f"{m} {k_}" for m in NO_HARM.index for k_ in NO_HARM.columns if NO_HARM.loc[m, k_] < 0]
print("all metrics equal or better" if not worse else f"WORSE on: {', '.join(worse)}")

# ---- best model: results per scoring day ----
BEST = CV.groupby(["features", "model"])["PR-AUC"].mean().idxmax()      # 4-fold mean, unrounded (v9; was one rounded fold)
# reporting from here uses OUT-OF-FOLD scores of BEST (every customer, each scored by a model that never saw them), not fold 0
# alone, which also helped choose BEST (v10). BEST was still chosen on these same folds: the out-of-time check is the clean test
p_oof = OOF[BEST]
test_df = data[is_test].reset_index(drop=True)                               # fold 0, kept for the permutation importance
per_s = []
for s_day, g in data.groupby("scoring_day"):
    idx = g.index.to_numpy()
    yt, ps = g["churn_next15"].to_numpy(), p_oof[idx]
    prec, rec, lift, acc = top_k(ps, yt, 0.10)
    per_s.append({"scoring day": s_day, "rows": len(g), "churners": int(yt.sum()), "base rate %": 100 * yt.mean(),
                  "PR-AUC": average_precision_score(yt, ps) if yt.any() else np.nan,
                  "top 10% precision %": 100 * prec, "top 10% recall %": 100 * rec, "top 10% accuracy %": 100 * acc,
                  "top 10% lift": lift})
PER_S = pd.DataFrame(per_s).set_index("scoring day").round(3)
print(f"\nBest model ({BEST[1]}, {BEST[0]}), by scoring day (out-of-fold, all customers):")
print(PER_S.to_string())

# ---- permutation importance (best model, held-out rows; drop in PR-AUC when one feature is shuffled) ----
model_b, cols_b = FITTED[BEST]
Xt = prep(test_df, cols_b)
pi = permutation_importance(model_b, Xt, test_df["churn_next15"].to_numpy(), scoring="average_precision",
                            n_repeats=5, random_state=SEED)
IMPORTANCE = (pd.DataFrame({"feature": cols_b, "PR-AUC drop": pi.importances_mean, "sd": pi.importances_std})
              .sort_values("PR-AUC drop", ascending=False).reset_index(drop=True).round(4))
print("\nTop 15 features (PR-AUC drop when shuffled):")
print(IMPORTANCE.head(15).to_string())

OOF_RESULT = {"test rows": len(y), "test churners": int(y.sum()), "base rate %": 100 * y.mean(),
              "PR-AUC": average_precision_score(y, p_oof), "ROC-AUC": roc_auc_score(y, p_oof),
              "within-day PR-AUC": within_day(p_oof, y, sday)}
OOF_RESULT["PR-AUC lift"] = OOF_RESULT["PR-AUC"] / y.mean()
for frac in (0.05, 0.10):
    prec, rec, lift, acc = top_k(p_oof, y, frac)
    OOF_RESULT |= {f"top {frac:.0%} precision %": 100 * prec, f"top {frac:.0%} recall %": 100 * rec,
                   f"top {frac:.0%} lift": lift, f"top {frac:.0%} accuracy %": 100 * acc}
r = OOF_RESULT
print(f"\nHOW TO READ (out-of-fold, all customers): {r['base rate %']:.1f}% of rows churn in the next 15 days (random). "
      f"The {BEST[1]} model's riskiest 10% of rows are {r['top 10% precision %']:.1f}% churners = {r['top 10% lift']:.1f}x random, "
      f"and they catch {r['top 10% recall %']:.1f}% of the churners. PR-AUC {r['PR-AUC']:.3f} vs {r['base rate %'] / 100:.3f} "
      f"for random = {r['PR-AUC lift']:.1f}x. Compare 'baseline' and '+ return depth' to see how much depth adds, "
      f"and the 4-fold check for whether the gain holds on every customer fold.")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Selection check: would the same blocks be chosen without the test customers? (v9)
# MAGIC The blocks and the app-behaviour events were chosen while looking at all customers, including those later used as 4-fold
# MAGIC test customers, so the 4-fold gains above are **development results**. The cell below re-makes every choice inside each
# MAGIC fold using the training customers only, then scores the untouched fold. If the choices and scores hold, the gains did not
# MAGIC come from peeking. The cleanest test is the out-of-time check after it (a later cohort, never used for any choice).

# COMMAND ----------

# =============================================================================
#  SELECTION CHECK (run the model cell first; switch off with RUN_SELECTION_CHECK = False, about 100 model fits)
#    for each outer fold f (user_id % 4):
#      1. inner choice: on the 3 training folds only, 3 inner folds ((user_id // 4) % 3) compare the within-day PR-AUC of
#         "all blocks" with "all blocks without <block>" (gradient boosting); the block is kept only if it helps there
#      2. outer score: gradient boosting with only the kept blocks, trained on the training folds, scored on fold f;
#         compared with the full model's score on the same fold (from the 4-fold check)
#      3. event screen on training customers only, over ALL events (v10): which events pass |z| >= SCREEN_Z, how many of the
#         chosen app-behaviour events are among them, and which other events would have been shortlisted instead
#    Grouping events into families was a manual step and cannot be re-made here; the out-of-time check is the clean test
# =============================================================================
RUN_SELECTION_CHECK = True
if RUN_SELECTION_CHECK and "+ return depth + all blocks" in FEATURE_SETS:
    make_gb = MODELS["gradient boosting"]
    sel_rows = []
    for f_ in range(4):
        tr = fold != f_
        d_tr, y_tr, s_tr = data[tr].reset_index(drop=True), y[tr], sday[tr]
        inner = ((d_tr["user_id"] // 4) % 3).to_numpy()

        def inner_wd(cols):
            X_ = prep(d_tr, cols)
            return np.mean([within_day(make_gb().fit(X_[inner != g_], y_tr[inner != g_]).predict_proba(X_[inner == g_])[:, 1],
                                       y_tr[inner == g_], s_tr[inner == g_]) for g_ in range(3)])

        full_wd = inner_wd(FEATURE_SETS["+ return depth + all blocks"])
        keep = [b for b in OPTIONAL_FEATURES if full_wd - inner_wd(FEATURE_SETS[f"all blocks without {b}"]) > 0]
        cols = FEATURES + DEPTH_FEATURES + [c_ for b in keep for c_ in OPTIONAL_FEATURES[b]]
        X_all, te = prep(data, cols), fold == f_
        p = make_gb().fit(X_all[~te], y[~te]).predict_proba(X_all[te])[:, 1]
        prec, rec, _, acc = top_k(p, y[te], 0.10)
        full = CV[(CV["features"] == "+ return depth + all blocks") & (CV["model"] == "gradient boosting") & (CV["fold"] == f_)].iloc[0]
        sel_rows.append({"fold": f_, "blocks dropped by the training-only choice": ", ".join(b for b in OPTIONAL_FEATURES if b not in keep) or "none",
                         "PR-AUC": average_precision_score(y[te], p), "within-day PR-AUC": within_day(p, y[te], sday[te]),
                         "top 10% precision %": 100 * prec, "top 10% recall %": 100 * rec, "top 10% accuracy %": 100 * acc,
                         "full model PR-AUC": full["PR-AUC"], "full model within-day": full["within-day PR-AUC"],
                         "full model top 10% precision %": full["top 10% precision %"]})
    SELECTION_CHECK = pd.DataFrame(sel_rows).set_index("fold")
    print("Blocks chosen on training customers only, scored on the untouched fold (gradient boosting):")
    print(SELECTION_CHECK.round(4).to_string())
    m_ = SELECTION_CHECK.select_dtypes("number").mean()
    print(f"mean: training-only choice PR-AUC {m_['PR-AUC']:.4f} / within-day {m_['within-day PR-AUC']:.4f} vs full model "
          f"{m_['full model PR-AUC']:.4f} / {m_['full model within-day']:.4f}")

    if "APP_FAMILIES" in globals() and "first_seen" in globals():
        SCREEN_Z = 3
        app_events = [e_ for evs in APP_FAMILIES.values() for e_ in evs]
        known = set(IN_MODEL) if "IN_MODEL" in globals() else set()
        lab_f = data[["user_id", "scoring_day", "churn_next15", "return_flow_events"]].assign(
            grp=lambda t: t["return_flow_events"] > 0, fold_=lambda t: t["user_id"] % 4)
        dn = first_seen.merge(lab_f, on="user_id")
        dn = dn[dn["first_day"] < dn["scoring_day"]]
        screen_rows = []
        for f_ in range(4):
            L, Dn = lab_f[lab_f["fold_"] != f_], dn[dn["fold_"] != f_]
            tot_ = L.groupby("grp")["churn_next15"].agg(n="size", c="sum")
            w_ = Dn.groupby(["event", "grp"])["churn_next15"].agg(n1="size", c1="sum").join(tot_, on="grp")
            w_ = w_[(w_["n1"] >= SCREEN_MIN_ROWS) & (w_["n"] - w_["n1"] >= SCREEN_MIN_ROWS)]
            p1, n0 = w_["c1"] / w_["n1"], w_["n"] - w_["n1"]
            p0 = (w_["c"] - w_["c1"]) / n0
            z = (p1 - p0) / np.sqrt(p1 * (1 - p1) / w_["n1"] + p0 * (1 - p0) / n0)
            zmax = z.abs().groupby(level="event").max()
            passed = zmax >= SCREEN_Z
            new_ = zmax[passed & ~zmax.index.isin(known)].sort_values(ascending=False)
            screen_rows.append({"fold": f_, "events passing (all)": int(passed.sum()),
                                **{fam: f"{int(passed.reindex(evs).fillna(False).sum())}/{len(evs)}" for fam, evs in APP_FAMILIES.items()},
                                "top events passing that are not in the model": ", ".join(new_.index[:5])})
        print(f"\nEvent screen re-made on the training customers only, over ALL events (|z| >= {SCREEN_Z}):")
        print(pd.DataFrame(screen_rows).set_index("fold").to_string())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Out-of-time check: train on one cohort, test on a later one (v9)
# MAGIC The cleanest test: a later cohort that played no part in any choice, scored by a model **frozen** before its outcomes were
# MAGIC known. A training-cohort run with `FREEZE_SNAPSHOT = True` freezes a dated snapshot and a spec (features, model
# MAGIC settings, window, label wait) in the `MoEngage churn presentation` folder; one exists for data to 23-Nov-2026. A later
# MAGIC cohort's run sets `TRAIN_SNAPSHOT` and `TRAIN_CUTOFF` (the simulated training date): training uses only labels known by the
# MAGIC cut-off, and testing uses only rows scored after it. With the 30-day label wait, a fair September test needs data to about
# MAGIC early January.

# COMMAND ----------

# =============================================================================
#  OUT-OF-TIME CHECK (v10: frozen and cut-off aware; run the model cell first)
#    On the TRAINING cohort run (COHORT_TAG == TRAIN_COHORT) it only lists the frozen snapshots, unless
#    FREEZE_SNAPSHOT = True: then it FREEZES what will be tested:
#      * an immutable snapshot of the feature table, named with the data date (never overwritten)
#      * a spec file with the feature lists, model settings, window and label wait used
#    On a LATER cohort run it does a clean historical test:
#      * training rows: from TRAIN_SNAPSHOT, only rows whose label was final by TRAIN_CUTOFF, with the label AS KNOWN THEN
#        (request in the window AND its FULL pickup on or before TRAIN_CUTOFF)
#      * test rows: this run's final rows scored on or after TRAIN_CUTOFF (so no test outcome was known when training)
#      * features and model settings: from the frozen spec, checked against this notebook
#    The test is only as clean as TRAIN_CUTOFF is honest: set it to the date the model would really have been trained.
# =============================================================================
import json, os
TRAIN_COHORT = "2026-08"
TRAIN_SNAPSHOT = ""          # e.g. churn_feature_table_2026-08_asof_20261123.csv (set on the later cohort's run)
TRAIN_CUTOFF = ""            # e.g. "2026-11-01": the simulated training date
FREEZE_SNAPSHOT = False      # True (training cohort only): save today's feature table + spec for a later test
SNAPSHOT_FOLDER = "/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/MoEngage churn presentation"
OOT_SETS = [s_ for s_ in ["+ return depth + service requests", "all blocks without app behaviour", "+ return depth + all blocks"]
            if s_ in FEATURE_SETS]
folder = SNAPSHOT_FOLDER
model_spec = {m_name: repr(make()) for m_name, make in MODELS.items()}
if COHORT_TAG == TRAIN_COHORT and not FREEZE_SNAPSHOT:
    frozen = sorted(f_ for f_ in os.listdir(folder) if f_.startswith("churn_feature_table_") and "_asof_" in f_) \
        if os.path.isdir(folder) else []
    print(f"training cohort ({COHORT_TAG}): nothing to test yet. Frozen snapshots in {folder}: {', '.join(frozen) or 'none'}. "
          "Set FREEZE_SNAPSHOT = True to freeze today's feature table for a later out-of-time test.")
elif COHORT_TAG == TRAIN_COHORT:
    tag = f"{COHORT_TAG}_asof_{DATA_END:%Y%m%d}"
    snap, spec_path = f"{folder}/churn_feature_table_{tag}.csv", f"{folder}/oot_frozen_spec_{tag}.json"
    if os.path.exists(snap):
        print(f"snapshot already frozen, not overwritten: {snap}")
    else:
        FEATURE_TABLE.to_csv(snap, index=False)
        json.dump({"feature_sets": {s_: FEATURE_SETS[s_] for s_ in OOT_SETS}, "models": model_spec, "window": WINDOW,
                   "label_buffer_days": LABEL_BUFFER_DAYS, "data_end": f"{DATA_END:%Y-%m-%d}"}, open(spec_path, "w"), indent=1)
        print(f"frozen for out-of-time tests:\n  {snap}\n  {spec_path}")
elif not (TRAIN_SNAPSHOT and TRAIN_CUTOFF):
    print("Set TRAIN_SNAPSHOT (a frozen snapshot file name) and TRAIN_CUTOFF (the simulated training date) to run the test.")
else:
    cutoff = pd.Timestamp(TRAIN_CUTOFF)
    spec = json.load(open(f"{folder}/{TRAIN_SNAPSHOT.replace('churn_feature_table_', 'oot_frozen_spec_').replace('.csv', '.json')}"))
    assert spec["models"] == model_spec, "model settings changed since the snapshot was frozen"
    assert spec["window"] == WINDOW and spec["label_buffer_days"] == LABEL_BUFFER_DAYS, "window or label wait changed"
    tr = pd.read_csv(f"{folder}/{TRAIN_SNAPSHOT}", parse_dates=["acquired", "scoring_date"])
    tr = tr[tr["acquired"] + pd.to_timedelta(tr["window_end"] + LABEL_BUFFER_DAYS, unit="D") <= cutoff].copy()
    tr["churn_next15"] = (tr["decision_day_n"].between(tr["scoring_day"], tr["window_end"])
                          & (tr["acquired"] + pd.to_timedelta(tr["pickup_day_n"], unit="D") <= cutoff)).astype(int)
    te_mask = (data["scoring_date"] >= cutoff).to_numpy()
    te, yt = data[te_mask].reset_index(drop=True), y[te_mask]
    print(f"train: {len(tr):,} rows of {TRAIN_COHORT} final by {cutoff:%d-%b-%Y} ({int(tr['churn_next15'].sum()):,} churners, "
          f"labels as known then); test: {len(te):,} rows of {COHORT_TAG} scored on/after the cut-off ({int(yt.sum()):,} churners)")
    if len(tr) == 0 or len(te) == 0 or yt.sum() == 0:
        print("Not enough rows on one side yet: wait until more labels are final, or move TRAIN_CUTOFF.")
    else:
        oot_rows = []
        for set_name, cols in spec["feature_sets"].items():
            for m_name, make in MODELS.items():
                p = make().fit(prep(tr, cols), tr["churn_next15"].to_numpy()).predict_proba(prep(te, cols))[:, 1]
                row_ = {"features": set_name, "model": m_name, "PR-AUC": average_precision_score(yt, p),
                        "within-day PR-AUC": within_day(p, yt, te["scoring_day"].to_numpy()), "ROC-AUC": roc_auc_score(yt, p)}
                for frac in (0.05, 0.10):
                    prec, rec, _, acc = top_k(p, yt, frac)
                    row_ |= {f"top {frac:.0%} precision %": 100 * prec, f"top {frac:.0%} recall %": 100 * rec,
                             f"top {frac:.0%} accuracy %": 100 * acc}
                oot_rows.append(row_)
        OOT = pd.DataFrame(oot_rows).set_index(["features", "model"])
        print(f"accuracy of always 'no churn' on the test rows: {100 * (1 - yt.mean()):.2f}%")
        print(OOT.round(4).to_string())

# COMMAND ----------

# =============================================================================
#  CHARTS (run the model cell first)
#    1. Lift in the riskiest k% of rows, every model vs random (= 1)
#    2. Top 15 features of the best model
# =============================================================================
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e5e4e0"
COLOURS = {("+ return depth", "gradient boosting"): "#eb6834", ("+ return depth", "logistic regression"): "#2a78d6",
           ("+ return depth, without dues", "gradient boosting"): "#f2a77f",
           ("+ return depth, without dues", "logistic regression"): "#86b6ef",
           ("baseline", "gradient boosting"): "#9b9a94", ("baseline", "logistic regression"): "#c9c8c2"}


def tidy(ax, title, xlabel=None, grid_axis="y"):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)


yt = y                                       # out-of-fold scores, all customers (v10)
fracs = np.arange(0.02, 0.51, 0.02)
fig, axes = plt.subplots(1, 2, figsize=(16, 5.5), facecolor=SURFACE)

ax = axes[0]
# only the milestone feature sets, for the best model type (every set and model is in RESULTS / CV above)
MILESTONES = {"baseline": "#c9c8c2", "+ return depth": "#86b6ef", "+ return depth + service requests": "#2a78d6",
              "+ return depth + all blocks": "#eb6834"}
for set_name, colour in MILESTONES.items():
    key = (set_name, BEST[1])
    if key not in OOF:
        continue
    lifts = [top_k(OOF[key], yt, fr)[2] for fr in fracs]
    ax.plot(100 * fracs, lifts, color=colour, linewidth=2.4 if key == BEST else 1.6,
            label=f"{set_name}" + ("  (best)" if key == BEST else ""))
ax.axhline(1, color=MUTED, linestyle="--", linewidth=1)
ax.text(50, 1.03, "random", color=MUTED, ha="right", fontsize=8)
ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
ax.legend(frameon=False, fontsize=8.5)
tidy(ax, f"Lift in the riskiest k% of rows, {BEST[1]} (out-of-fold, all customers; base rate {100 * yt.mean():.1f}%)",
     xlabel="riskiest k% of rows by model score")

ax = axes[1]
MIN_DROP = 0.001                      # features whose shuffle costs less than this PR-AUC are not drawn (named below)
top = IMPORTANCE[IMPORTANCE["PR-AUC drop"] >= MIN_DROP].head(15).iloc[::-1]
low = IMPORTANCE.loc[IMPORTANCE["PR-AUC drop"] < MIN_DROP, "feature"]
ax.barh(top["feature"], top["PR-AUC drop"], xerr=top["sd"], color="#eb6834", ecolor=MUTED)
for yy, v in enumerate(top["PR-AUC drop"]):
    ax.text(v, yy, f" {v:.3f}", va="center", fontsize=8, color=INK)
ax.tick_params(axis="y", labelsize=8.5, colors=INK)
tidy(ax, f"Features that matter, {BEST[1]} ({BEST[0]}): PR-AUC drop when shuffled", grid_axis="x")
if len(low):
    ax.text(0, -0.09, f"Not drawn (PR-AUC drop under {MIN_DROP}): " + ", ".join(low), transform=ax.transAxes,
            fontsize=7.5, color=MUTED, va="top", wrap=True)

fig.suptitle(f"August-2026 joiners, scored on days {', '.join(map(str, S_DAYS))}: churn request in the next 15 days",
             x=0.01, ha="left", fontsize=12, color=INK)
fig.tight_layout()
plt.show()


# COMMAND ----------

# MAGIC %md
# MAGIC ## Model scorecard
# MAGIC **Left:** the best model (orange) against random picking (grey). Bold = how many times better than random.
# MAGIC PR-AUC and the top 5% / 10% precision answer "how many leavers are in the call list". Recall answers "what share of all
# MAGIC leavers does the top 10% list reach". ROC-AUC is the chance a leaver scores higher than a stayer (0.5 = random).
# MAGIC **Right:** the same top-10% list on each scoring day: how many times better than random, and the share of that day's
# MAGIC leavers it catches.

# COMMAND ----------

# =============================================================================
#  MODEL SCORECARD (run the model cell first)
#    1. Best model vs random picking: PR-AUC, ROC-AUC, and precision in the top 5% / 10%
#    2. Top 10% lift by scoring day
# =============================================================================
import matplotlib.pyplot as plt

INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e5e4e0"
MODEL_C, RANDOM_C = "#eb6834", "#c9c8c2"
r = OOF_RESULT                               # out-of-fold, all customers (v10)
base = r["base rate %"]

fig, axes = plt.subplots(1, 2, figsize=(16, 5.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.4, 1]})

# ---- 1. model vs random ----
ax = axes[0]
metrics = [("PR-AUC", 100 * r["PR-AUC"], base, "%"),
           ("ROC-AUC", 100 * r["ROC-AUC"], 50, "%"),
           ("Top 5% precision", r["top 5% precision %"], base, "%"),
           ("Top 10% precision", r["top 10% precision %"], base, "%"),
           ("Top 10% recall", r["top 10% recall %"], 10, "%")]
xs, w = np.arange(len(metrics)), 0.38
for i, (name, val, rnd, _) in enumerate(metrics):
    ax.bar(i - w / 2, val, w - 0.02, color=MODEL_C, label="model" if i == 0 else None)
    ax.bar(i + w / 2, rnd, w - 0.02, color=RANDOM_C, label="random" if i == 0 else None)
    ax.text(i - w / 2, val, f"{val:.1f}%" if name not in ("PR-AUC", "ROC-AUC") else f"{val / 100:.3f}", ha="center", va="bottom",
            fontsize=9, color=INK)
    ax.text(i + w / 2, rnd, f"{rnd:.1f}%" if name not in ("PR-AUC", "ROC-AUC") else f"{rnd / 100:.3f}", ha="center", va="bottom",
            fontsize=9, color=MUTED)
    if name != "ROC-AUC":
        ax.text(i, max(val, rnd) * 1.12 + 2, f"{val / rnd:.1f}x", ha="center", fontsize=10, color=MODEL_C,
                fontweight="bold")
ax.set_xticks(xs, [m[0] for m in metrics], color=INK, fontsize=9)
ax.set_ylim(0, max(max(m[1], m[2]) for m in metrics) * 1.3)
ax.set_yticks([])
ax.legend(frameon=False, loc="upper right")
ax.set_facecolor(SURFACE)
for side in ["top", "right", "left"]:
    ax.spines[side].set_visible(False)
ax.set_title(f"{BEST[1].capitalize()} ({BEST[0]}) vs random, out-of-fold (every customer scored by a model that never saw them)\n"
             f"{int(r['test rows']):,} checks, {int(r['test churners']):,} churned in the next 15 days ({base:.1f}%); "
             f"bold = times better than random", loc="left", fontsize=11, color=INK)

# ---- 2. lift by scoring day ----
ax = axes[1]
lifts = PER_S["top 10% lift"]
bars = ax.bar(lifts.index.astype(str), lifts.values, color=MODEL_C, width=0.6)
for b, (s_day, row) in zip(bars, PER_S.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{row['top 10% lift']:.1f}x\n"
            f"{row['top 10% recall %']:.0f}% caught", ha="center", va="bottom", fontsize=9, color=INK)
ax.axhline(1, color=MUTED, linestyle="--", linewidth=1)
ax.text(len(lifts) - 0.5, 1.05, "random", color=MUTED, fontsize=8, ha="right")
ax.set_ylim(0, lifts.max() * 1.35)
ax.set_xlabel("scoring day (days after joining)", color=MUTED)
ax.set_facecolor(SURFACE)
ax.grid(axis="y", color=GRID)
ax.set_axisbelow(True)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
ax.set_title("Top 10% riskiest: times better than random, by scoring day\n(% caught = share of that day's churners in the list)",
             loc="left", fontsize=11, color=INK)

fig.tight_layout()
plt.show()


# COMMAND ----------

# MAGIC %md
# MAGIC ## Weight of each column (logistic regression)
# MAGIC These are the coefficients of the **logistic regression on the largest feature set**. The best model in the scorecard is
# MAGIC usually gradient boosting, which has no coefficients; its feature ranking is the "PR-AUC drop when shuffled" chart.
# MAGIC * **Weight:** each input is log-scaled (`log(1 + x)`, "days since" capped at 120) and then standardised before fitting.
# MAGIC   The weight is the change in the log-odds of churning in the next 15 days for **one standard deviation more of that
# MAGIC   log-scaled input, with every other input held fixed**. Orange = a higher value means higher odds; blue = lower odds.
# MAGIC * **Odds × per 1 SD:** exp(weight), on the same scale (1.4 = 40% higher odds). It is not a change per raw unit (per event or per day).
# MAGIC * **Share %:** the column's absolute weight as a share of the sum of absolute weights. It shows relative size, not importance
# MAGIC   to precision.
# MAGIC * **`_recency (recent visit)`:** "days since" columns are shown with the sign flipped so that **higher = more recent**. Only
# MAGIC   the sign changes; the model and its scores do not.
# MAGIC * Columns that move together (for example return-flow count and depth) can split weight between them, so read them together.
# MAGIC

# COMMAND ----------

# =============================================================================
#  FEATURE WEIGHTS: logistic regression on the largest feature set (+ return depth, plus any optional block in use)
#    weight   : the model's coefficient on the standardised feature, so all weights are comparable. + raises the churn
#               risk, - lowers it; a longer bar = a stronger push
#    recency  : days_since_last counts DAYS SINCE the last visit (small = recent), so its raw weight is negative.
#               Here it is shown flipped as "<family>_recency" (higher = more recent visit). Flipping the sign of a
#               standardised feature only flips its weight: same model, same size, same scores, easier to read.
#    odds x   : exp(weight) = how the odds of churning in the next 15 days change for one standard deviation more
#    share %  : |weight| / sum of all |weights|
#  Related columns (events and events_last7/14/30) carry the same signal and can split the weight between them.
# =============================================================================
import matplotlib.pyplot as plt

LR_SET = max(FEATURE_SETS, key=lambda s_: len(FEATURE_SETS[s_]))
lr_model, lr_cols = FITTED[(LR_SET, "logistic regression")]
coef = lr_model.named_steps["logisticregression"].coef_[0]
WEIGHTS = pd.DataFrame({"model column": lr_cols, "weight": coef})
flip = WEIGHTS["model column"].str.endswith(("_days_since_last", "_days_since_deepest"))
WEIGHTS.loc[flip, "weight"] *= -1                                                   # days since -> recency
WEIGHTS["feature"] = (WEIGHTS["model column"].str.replace("_days_since_last", "_recency (recent visit)", regex=False)
                     .str.replace("_days_since_deepest", "_deepest_recency (recent deep visit)", regex=False))
WEIGHTS["odds x per 1 SD"] = np.exp(WEIGHTS["weight"])
WEIGHTS["share %"] = 100 * WEIGHTS["weight"].abs() / WEIGHTS["weight"].abs().sum()
WEIGHTS["direction"] = np.where(WEIGHTS["weight"] > 0, "higher -> more churn", "higher -> less churn")
WEIGHTS = (WEIGHTS[["feature", "weight", "odds x per 1 SD", "share %", "direction", "model column"]]
           .sort_values("weight", key=np.abs, ascending=False).reset_index(drop=True).round(3))
print(f"Logistic regression weights, feature set '{LR_SET}' ({len(lr_cols)} columns), strongest first:")
print(WEIGHTS.to_string())
top2 = WEIGHTS.head(2)
print(f"\nHOW TO READ: the top two columns carry {top2['share %'].sum():.0f}% of the total weight. "
      + " ".join(f"{r['feature']}: one standard deviation more of its log-scaled input (other inputs held fixed) multiplies the "
                 f"odds of churning in the next 15 days by "
                 f"{r['odds x per 1 SD']:.2f} ({100 * (r['odds x per 1 SD'] - 1):+.0f}%)." for _, r in top2.iterrows())
      + "")

# ---- charts ----
INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e5e4e0"
UP, DOWN = "#eb6834", "#2a78d6"


def tidy(ax, title, xlabel=None, grid_axis="x"):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis=grid_axis, color=GRID)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)


# 1. weights: only columns with at least MIN_SHARE % of the total weight are drawn; the rest are named under the chart
#    (they stay in the model and in the table above; this only keeps the chart readable)
MIN_SHARE = 1.0
shown, hidden = WEIGHTS[WEIGHTS["share %"] >= MIN_SHARE], WEIGHTS[WEIGHTS["share %"] < MIN_SHARE]
t = shown.iloc[::-1]
fig, ax = plt.subplots(figsize=(11, 0.45 * len(t) + 2.0), facecolor=SURFACE)
ax.barh(t["feature"], t["weight"], color=np.where(t["weight"] > 0, UP, DOWN))
for yy, (v, sh) in enumerate(zip(t["weight"], t["share %"])):
    ax.text(v, yy, f" {v:+.3f} ({sh:.1f}%) ", va="center", ha="left" if v >= 0 else "right", fontsize=8.5, color=INK)
ax.axvline(0, color=MUTED, linewidth=1)
lim = t["weight"].abs().max() * 1.45
ax.set_xlim(-lim, lim)
ax.tick_params(axis="y", labelsize=9, colors=INK)
tidy(ax, f"Weight of each column: logistic regression '{LR_SET}' (the scorecard winner is {BEST[1]}, {BEST[0]})\n"
         "orange = higher value -> more churn, blue = higher value -> less churn; label = weight (share of total)",
     xlabel="weight: change in log-odds of churning in the next 15 days per 1 standard deviation of the log-scaled input (others fixed)")
if len(hidden):
    fig.text(0.01, 0.005, f"Not drawn (under {MIN_SHARE:.0f}% of the weight each, {hidden['share %'].sum():.1f}% together): "
             + ", ".join(hidden["feature"]), fontsize=8, color=MUTED, wrap=True)
fig.tight_layout(rect=(0, 0.04 if len(hidden) else 0, 1, 1))
plt.show()




# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. One-off findings (they do not change the model)
# MAGIC Churners and the return events before their request, and the return-flow funnel (where churners could still be saved).

# COMMAND ----------

# =============================================================================
#  CHURNERS AND RETURN EVENTS BEFORE THE REQUEST (run the setup and app-events cells first)
#    churners     : placed the churning request (the one behind the first FULL pickup) within 90 days of joining
#    return event : any return-flow event (return screen, PSMT pop-up, items, reason, retention pitch, offers,
#                   pickup quote / slot, success page). Every deeper step comes after the return screen, so the
#                   notebook's 5 return-flow events give the same split
#    before       : on a day (IST) before the request day. The request day itself holds the session that placed it
#  These churners can only be ranked early by the model if they did something in the app before the request.
# =============================================================================
RETURN_EVENTS = set(STEP_OF) | {SUBMITTED}
GROUPS = ["return events before the request day", "no return event before: only on the request day",
          "no return event before: none at all, even that day"]
churners_ = seen.loc[seen["outcome"] == OUTCOMES[0], ["user_id", "decision_day_n"]]
r_ = evd[evd["event"].isin(RETURN_EVENTS)].merge(churners_, on="user_id")
before_ = set(r_.loc[r_["day_n"] < r_["decision_day_n"], "user_id"])
on_day_ = set(r_.loc[r_["day_n"] == r_["decision_day_n"], "user_id"])
churners_ = churners_.assign(group=np.select([churners_["user_id"].isin(before_), churners_["user_id"].isin(on_day_)],
                                             GROUPS[:2], GROUPS[2]))

n_join, n_churn = len(k), int((k["outcome"] == OUTCOMES[0]).sum())
CHURNER_EVENTS = churners_["group"].value_counts().reindex(GROUPS).rename("churners").to_frame()
CHURNER_EVENTS.loc["no return event before the request day (total)"] = CHURNER_EVENTS.loc[GROUPS[1:], "churners"].sum()
CHURNER_EVENTS["share of churners %"] = (100 * CHURNER_EVENTS["churners"] / len(churners_)).round(1)
print(f"{n_join:,} joined in August 2026; {n_churn:,} ({n_churn / n_join:.1%}) churned within {CHURN_DAYS} days; "
      f"{len(churners_):,} of them have a MoEngage id (the rows below)")
print(CHURNER_EVENTS.to_string())

# by when the request was placed (days after joining)
REQ_BANDS, REQ_LABELS = [-1, 14, 30, 60, CHURN_DAYS], ["0-14", "15-30", "31-60", "61-90"]
CHURNER_EVENTS_BY_DAY = pd.crosstab(pd.cut(churners_["decision_day_n"], REQ_BANDS, labels=REQ_LABELS), churners_["group"],
                                    margins=True, margins_name="all").reindex(columns=GROUPS + ["all"])
CHURNER_EVENTS_BY_DAY["no return event before %"] = (100 * CHURNER_EVENTS_BY_DAY[GROUPS[1:]].sum(axis=1)
                                                    / CHURNER_EVENTS_BY_DAY["all"]).round(1)
CHURNER_EVENTS_BY_DAY.index.name, CHURNER_EVENTS_BY_DAY.columns.name = "request day after joining", None
print("\nby request day after joining:")
print(CHURNER_EVENTS_BY_DAY.to_string())
print(f"\nHOW TO READ: {CHURNER_EVENTS.iloc[-1]['share of churners %']:.1f}% of churners gave no return-flow signal "
      f"before the day they asked to leave. Most of them ({CHURNER_EVENTS.loc[GROUPS[1], 'churners']:,}) opened the return "
      f"flow for the first time in the session where they placed the request; {CHURNER_EVENTS.loc[GROUPS[2], 'churners']:,} "
      f"have no return event at all (request placed outside the app, or not tracked).")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Return-flow funnel: where to focus
# MAGIC Each bar is the customers who got at least that far into the return flow (churners counted up to their request day).
# MAGIC Orange = churned within 90 days, grey = did not. The right chart shows the churn rate of customers who left the funnel at
# MAGIC each point, and of everyone who saw the retention pitch, split by whether they accepted an offer.
# MAGIC Set `POPULATION = "past day 90"` to see only joiners whose 90 days have ended (final labels).

# COMMAND ----------

# =============================================================================
#  RETURN-FLOW FUNNEL: where customers go in the return flow, and where churners could still be saved
#  (run the setup and app-events cells first)
#    stages   : 0 joined -> 1 opened the return screen -> 2 selected items -> 3 selected a reason
#               -> 4 saw the retention pitch -> 5 declined the offers / pickup quote -> 6 submitted a return
#    reached  : the customer's deepest stage on days 0-90 after joining is this stage or deeper (so the funnel
#               only narrows; a missed tracking event in between does not break it)
#    window   : churners up to and including their request day (what they did after asking to leave is ignored);
#               everyone else days 0-90 (or to the data date)
#    churned  : placed the churning request within 90 days of joining (as in the setup cell)
#    POPULATION = "all" (every August joiner) or "past day 90" (only joiners whose 90 days have ended: final labels)
# =============================================================================
import matplotlib.pyplot as plt

POPULATION = "all"
FUNNEL_STEP = STEP_OF | {SUBMITTED: 6}
STAGES = ["0 joined", "1 opened the return screen", "2 selected items", "3 selected a reason", "4 saw the retention pitch",
          "5 declined the offers / pickup quote", "6 submitted a return"]
ACCEPT = "Returns Scratch Card CTA Apply offer Clicked"

pop = seen[["user_id", "acquired", "outcome", "decision_day_n"]].copy()
pop["churned"] = pop["outcome"] == OUTCOMES[0]
if POPULATION == "past day 90":
    pop = pop[pop["acquired"] + pd.Timedelta(days=CHURN_DAYS) <= DATA_END]
fx = evd[evd["event"].isin(FUNNEL_STEP)].merge(pop[["user_id", "churned", "decision_day_n"]], on="user_id")
fx = fx[~fx["churned"] | (fx["day_n"] <= fx["decision_day_n"])]
pop["deepest"] = pop["user_id"].map(fx.assign(stage=fx["event"].map(FUNNEL_STEP)).groupby("user_id")["stage"].max()).fillna(0).astype(int)
pop["accepted_offer"] = pop["user_id"].isin(fx.loc[fx["event"] == ACCEPT, "user_id"])

rows = []
for s, name in enumerate(STAGES):
    reached, stopped = pop[pop["deepest"] >= s], pop[pop["deepest"] == s]
    rows.append({"stage": name, "customers": len(reached), "churned": int(reached["churned"].sum()),
                 "churn rate %": 100 * reached["churned"].mean(),
                 "stopped here": len(stopped), "churned among stopped here": int(stopped["churned"].sum()),
                 "churn rate of stopped %": 100 * stopped["churned"].mean() if len(stopped) else np.nan})
FUNNEL = pd.DataFrame(rows).set_index("stage")
FUNNEL.insert(1, "% of joiners", 100 * FUNNEL["customers"] / len(pop))
FUNNEL.insert(2, "% of previous stage", 100 * FUNNEL["customers"] / FUNNEL["customers"].shift())
FUNNEL.insert(5, "% of all churners", 100 * FUNNEL["churned"] / pop["churned"].sum())
pitch = pop[pop["deepest"] >= 4]
PITCH = (pitch.groupby(pitch["accepted_offer"].map({True: "accepted an offer", False: "did not accept"}))["churned"]
         .agg(customers="size", churned="sum", churn_rate_pct="mean"))
PITCH["churn_rate_pct"] = (100 * PITCH["churn_rate_pct"]).round(1)
print(f"{POPULATION}: {len(pop):,} August joiners, {int(pop['churned'].sum()):,} churned within {CHURN_DAYS} days")
print(FUNNEL.round(1).to_string())
print("\nat the retention pitch (stage 4 or deeper):")
print(PITCH.to_string())

# ---- where to focus (computed) ----
n_ch = pop["churned"].sum()
p4, p5, p6 = (FUNNEL.loc[STAGES[i]] for i in (4, 5, 6))
acc_n = int(PITCH.loc["accepted an offer", "customers"]) if "accepted an offer" in PITCH.index else 0
print(f"\nWHERE TO FOCUS:\n"
      f" 1. Retention pitch: {p4['churned'] / n_ch:.0%} of all churners see it, but only {acc_n:,} of {int(p4['customers']):,} "
      f"customers who see it ({acc_n / p4['customers']:.1%}) accept an offer. Accepting: "
      f"{PITCH['churn_rate_pct'].get('accepted an offer', np.nan):.1f}% churn vs "
      f"{PITCH['churn_rate_pct'].get('did not accept', np.nan):.1f}% when not accepted.\n"
      f" 2. Declined the offers but did not submit: {int(p5['stopped here']):,} customers, "
      f"{p5['churn rate of stopped %']:.1f}% churn later: a follow-up after the decline can still reach them.\n"
      f" 3. Submitted a return but did not churn: {int(p6['customers'] - p6['churned']):,} of {int(p6['customers']):,} "
      f"submitters (partial returns or cancelled requests): the save after the request is a third point.\n"
      f" 4. Opened the return screen only: {int(FUNNEL.loc[STAGES[1], 'stopped here']):,} customers stop there at "
      f"{FUNNEL.loc[STAGES[1], 'churn rate of stopped %']:.1f}% churn: mostly browsing, low priority.")

# ---- chart 1: funnel (bar width = customers; orange = churned, grey = did not churn) ----
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
CH_C, ST_C = "#eb6834", "#c9c8c2"
f_ = FUNNEL.iloc[1:]                                          # the joined bar would dwarf the others; it is in the title
fig, axes = plt.subplots(1, 2, figsize=(17, 6.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.6, 1]})
ax = axes[0]
maxw = f_["customers"].max()
for i, (name, r) in enumerate(f_.iterrows()):
    yy = len(f_) - 1 - i
    stay = r["customers"] - r["churned"]
    ax.barh(yy, r["churned"], left=-r["customers"] / 2, color=CH_C, height=0.72)
    ax.barh(yy, stay, left=-r["customers"] / 2 + r["churned"], color=ST_C, height=0.72)
    ax.text(-maxw / 2 - maxw * 0.02, yy, name, ha="right", va="center", fontsize=10, color=INK)
    prev = f"  ({r['% of joiners']:.0f}% of joiners)" if i == 0 else f"  ({r['% of previous stage']:.0f}% of previous)"
    ax.text(maxw / 2 + maxw * 0.02, yy, f"{int(r['customers']):,}{prev}\n{int(r['churned']):,} churned = {r['churn rate %']:.0f}%",
            ha="left", va="center", fontsize=9, color=INK)
ax.set_xlim(-maxw * 1.25, maxw * 1.05)
ax.axis("off")
ax.set_title(f"Return-flow funnel, August-2026 joiners ({POPULATION}): {len(pop):,} joined, {int(n_ch):,} churned in {CHURN_DAYS} days\n"
             f"bar = customers who reached the stage; orange = churned, grey = did not churn", loc="left", fontsize=11, color=INK)

# ---- chart 2: where customers leave the funnel, and the pitch outcome ----
ax = axes[1]
leave = pd.DataFrame({
    "label": ["opened screen only", "selected items, no reason", "reason, no pitch", "saw pitch, did not decline",
              "declined offers, did not submit", "pitch: accepted an offer", "pitch: did not accept"],
    "customers": list(FUNNEL["stopped here"].iloc[1:6]) + list(PITCH["customers"].reindex(["accepted an offer", "did not accept"]).fillna(0)),
    "rate": list(FUNNEL["churn rate of stopped %"].iloc[1:6]) + list(PITCH["churn_rate_pct"].reindex(["accepted an offer", "did not accept"]))})
leave = leave.iloc[::-1].reset_index(drop=True)
bars = ax.barh(leave["label"], leave["rate"], color=[CH_C if "pitch:" in l else "#2a78d6" for l in leave["label"]])
for yy, (v, n) in enumerate(zip(leave["rate"], leave["customers"])):
    ax.text(0 if pd.isna(v) else v, yy, f" {0 if pd.isna(v) else v:.1f}%  (n={int(n):,})", va="center", fontsize=9, color=INK)
ax.set_xlim(0, np.nanmax(leave["rate"]) * 1.45)
ax.tick_params(axis="y", labelsize=9.5, colors=INK)
ax.tick_params(axis="x", colors=MUTED)
ax.set_facecolor(SURFACE)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
ax.set_xlabel("churn rate within 90 days, %", color=MUTED)
ax.set_title("Churn rate within 90 days\nblue = left the funnel at that point\n"
             "orange = saw the retention pitch: accepted an offer or not", loc="left", fontsize=11, color=INK)
fig.tight_layout()
plt.show()