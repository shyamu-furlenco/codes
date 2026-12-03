"""Build churn_15d_oot_test (v14 code): train on July + August joiners (all scoring days), test on September + October joiners on
TEST_SCORING_DAYS, log every run to its own MLflow experiment with the same metric names as churn_15d_model. Source = out14 (= live v14)."""
import json, copy, os
SRC, OUT = "out14/churn_15d_model.ipynb", "out15"; os.makedirs(OUT, exist_ok=True)
t = lambda c: "".join(c["source"]); put = lambda c, s: c.__setitem__("source", s.splitlines(keepends=True))
def edit(c, old, new):
    s = t(c); assert s.count(old) == 1, (old[:70], s.count(old)); put(c, s.replace(old, new))
nb = json.load(open(SRC)); C = nb["cells"]
one = lambda key: copy.deepcopy(next(c for c in C if key in t(c)))
md = lambda s: {**copy.deepcopy(next(c for c in C if c["cell_type"] == "markdown")), "source": s.strip("\n").splitlines(keepends=True)}
def code(s):
    c = copy.deepcopy(one("#  MODEL HELPERS")); put(c, s.strip("\n") + "\n"); return c

README = """
# churn_15d_oot_test: does the model hold on later joiners? (out-of-time test)
**Question:** the current model, trained on **July + August** joiners, does it keep its precision, recall and PR-AUC on
**September** joiners, who played no part in building it? Tested on the first weekly scores (`TEST_SCORING_DAYS`,
days 14, 21, 28, 35 after joining).

**Built from `churn_15d_model` v14 on 03-Dec-2026** (same data, eligibility, label, features and model settings, copied). If the
model's features or settings change, regenerate this notebook. It never changes the main notebooks.

**How to use:** Run all. Only the Settings cell is meant to be edited (training / test months, test scoring days).

**Scores are tracked in MLflow** (`churn_15d_oot_experiment` in this folder), one run per run of this notebook, with the
**same metric names as `churn_15d_model`** (1_pr_auc .. 13_recall_top1), measured on the **test months**. The matching in-time
numbers (July + August, same scoring days, 4-fold) are logged as `intime_...`, so each run shows both. The last cell lists every run.

**How to read it:**
* A row counts only once its answer is final (30 days after its 15-day window). The coverage table shows how many final
  rows each month has per scoring day. October joiners are not tested yet: their first-35-day rows become final through
  January; then add "2026-10" to TEST_MONTHS (or test it on its own).
* Early scoring days have the lowest churn (about 1-1.5%), so precision here is lower than the main model's (which also scores
  days 49-84). Compare the test with the **in-time numbers on the same days**, not with `churn_15d_model`'s headline.
* **Like for like:** the test rows are scored by the same 4 fold models that produce the in-time numbers, with the same features,
  settings, eligibility, label rule and scoring days; pooled in-time rows match the test's mix of scoring days. The notebook prints
  this check ("LIKE-FOR-LIKE CHECK") and logs it as `comparison_setup.csv`.
* Every test number per scoring day has a **90% interval** (bootstrap over test customers). "Holds" = the in-time value lies inside it.
"""
settings = one("#  1. SETTINGS")
edit(settings, 'VERSION = "v14"\nCHANGE = ("+ account actions block (renewal commitment, bundle break, buy-out pricing, autopay switched off: 8 features); "\n'
               '          "metrics now also show precision / recall for the riskiest 1% and 2%")',
     'VERSION = "v14"                                      # the churn_15d_model version whose code this notebook copies\n'
     'CHANGE = "Out-of-time test: train July + August joiners, test September joiners on scoring days 14-35"')
edit(settings, 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-08-31"          # July + August joiners since v13 (MoEngage data from 27-Jun-2026)',
     'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-10-31"          # every month used below (the feature table is built once for all)\n'
     'TRAIN_MONTHS = ["2026-07", "2026-08"]                # joining months the model is trained on (all scoring days, as churn_15d_model)\n'
     'TEST_MONTHS = ["2026-09"]                            # later joining month(s) it is tested on (never used for training)\n'
     'TEST_SCORING_DAYS = [14, 21, 28, 35]                 # scoring days measured on the test months (first 4 weekly scores)\n'
     'N_BOOT = 200                                         # bootstrap resamples for the 90% intervals')
edit(settings, 'MLFLOW_EXPERIMENT = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/churn_15d_experiment"',
     'MLFLOW_EXPERIMENT = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/churn_15d_oot_experiment"   # separate from the main model')
edit(settings, 'LOG_RUN = globals().get("LOG_RUN", True)      # churn_15d_checks sets this to False, so its runs are not logged',
     'LOG_RUN = True                                 # every run is logged to MLflow (only when no sanity check failed)')
edit(settings, 'assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES)',
     'assert set(TEST_SCORING_DAYS) <= set(SCORING_DAYS), "TEST_SCORING_DAYS must be scoring days"\n'
     'assert not set(TRAIN_MONTHS) & set(TEST_MONTHS), "training and test months overlap"\n'
     'assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES)')

OOT_MD = """
## 4. Out-of-time test
Coverage (final rows per joining month and scoring day), the comparison per scoring day, then all metrics pooled over the test's
scoring days (in-time rows resampled to the test's mix of days), benchmarks, calibration and call-list sizes. The MLflow cell logs
the pooled test metrics; the chart shows each scoring day.
"""
OOT = r'''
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
'''
MLF = r'''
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
'''
CHART = r'''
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
'''
RUNS = r'''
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
'''
keep = [one(k) for k in ["#  SETUP: joiners between", "#  APP EVENTS", "#  OPTIONAL BLOCK: SERVICE REQUESTS", "#  OPTIONAL BLOCK: DAYS SINCE JOINING",
                         "#  OPTIONAL BLOCKS: CHECKOUT FACTS", "#  OPTIONAL BLOCK: APP BEHAVIOUR", "#  OPTIONAL BLOCK: ACCOUNT ACTIONS",
                         "#  ELIGIBILITY AS OF THE SCORING DAY", "#  FEATURE TABLE: one row per customer", "#  MODEL HELPERS"]]
cells = [md(README), settings, one("## 2. Data and features")] + keep + [one("## 3. Sanity checks"), one("#  3. SANITY CHECKS"),
         md(OOT_MD), code(OOT), code(MLF), code(CHART), md("## 5. Every out-of-time run (MLflow)"), code(RUNS)]
for c in cells:
    c.get("metadata", {}).pop("application/vnd.databricks.v1+cell", None)
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
nb["cells"] = cells
nb["metadata"].get("application/vnd.databricks.v1+notebook", {})["notebookName"] = "churn_15d_oot_test"
json.dump(nb, open(f"{OUT}/churn_15d_oot_test.ipynb", "w"), indent=1)
for c in cells:
    if c["cell_type"] == "code" and not t(c).startswith("%"): compile(t(c), "cell", "exec")
print(f"built {OUT}/churn_15d_oot_test.ipynb: {len(cells)} cells, all code compiles")
