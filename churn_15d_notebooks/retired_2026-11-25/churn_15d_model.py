# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_model: the current 15-day churn model, its scores, and the run log
# MAGIC **Question:** from what a customer has done so far (app use, service requests, orders), will they place the request to
# MAGIC leave in the **next 15 days**? Customers are scored on days 15, 30, 45, 60 and 75 after joining.
# MAGIC
# MAGIC **How to run:** set the version and change in `churn_15d_config`, then run all cells. The last cell compares the current
# MAGIC model with the previous version (`REFERENCE_*` in the config) and the baseline on every metric, runs the no-harm check,
# MAGIC and logs the run to MLflow (experiment `churn_15d_experiment` in this folder: open it to sort and compare runs) and to the CSV run log. History, change log and feature dictionary: `churn_15d_history`. Deep checks when
# MAGIC adding or removing features: `churn_15d_validation`.

# COMMAND ----------

# MAGIC %run ./churn_15d_config

# COMMAND ----------

# MAGIC %run ./churn_15d_features

# COMMAND ----------

# =============================================================================
#  RESULTS AND RUN LOG
#    sets    : baseline (return flow + dues), reference (REFERENCE_BLOCKS: the previous version), current (CURRENT_BLOCKS)
#    models  : logistic regression and gradient boosting
#    scores  : 4-fold (customers split by user_id % 4, each fold held out once) and held-out = fold 0; per-day table from
#              out-of-fold scores (every customer scored by a model that never saw them)
#    metrics : PR-AUC, within-day PR-AUC, ROC-AUC, and precision / recall / accuracy with the riskiest 5% and 10% flagged
#              (accuracy: compare with always saying "no churn", printed below; read only as up or down)
#    no-harm : current minus reference on every 4-fold metric, both models
#    log     : appended to RUN_LOG only when this cell reaches the end (one row per set and model)
# =============================================================================
import os
data = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)
y, sday, fold = data["churn_next15"].to_numpy(), data["scoring_day"].to_numpy(), (data["user_id"] % 4).to_numpy()
block_cols = lambda blocks: [c_ for b in blocks if b in OPTIONAL_FEATURES for c_ in OPTIONAL_FEATURES[b]]
SETS = {"baseline": FEATURES,
        "reference": FEATURES + DEPTH_FEATURES + block_cols(REFERENCE_BLOCKS),
        "current": FEATURES + DEPTH_FEATURES + block_cols(CURRENT_BLOCKS)}
LABEL = {"baseline": "baseline", "reference": f"reference ({REFERENCE_NAME})", "current": f"current ({VERSION})"}

rows, OOF = [], {}
for role, cols in SETS.items():
    X = prep(data, cols)
    for m_name, make in MODELS.items():
        oof = np.zeros(len(y))
        for f_ in range(4):
            te = fold == f_
            oof[te] = make().fit(X[~te], y[~te]).predict_proba(X[te])[:, 1]
            rows.append({"role": role, "model": m_name, "fold": f_, **scores(oof[te], y[te], sday[te])})
        OOF[(role, m_name)] = oof
CV = pd.DataFrame(rows)
FOURFOLD = CV.groupby(["role", "model"], sort=False)[METRICS].mean()
HELDOUT = CV[CV["fold"] == 0].set_index(["role", "model"])[METRICS]
BEST = FOURFOLD.loc["current", "PR-AUC"].idxmax()

print(f"{VERSION}: {CHANGE}")
print(f"final rows {len(data):,} ({int(y.sum()):,} churners, {100 * y.mean():.2f}%); scoring days {sorted(set(sday))}; "
      f"accuracy of always saying 'no churn' {100 * (1 - y.mean()):.2f}%\n")
show = FOURFOLD.rename(index=LABEL, level="role").round(3)
print("4-fold means (every metric):"); print(show.to_string())
nh = (FOURFOLD.loc["current"] - FOURFOLD.loc["reference"])
wins = {m_name: int((CV[(CV.role == "current") & (CV.model == m_name)].set_index("fold")["PR-AUC"]
                     > CV[(CV.role == "reference") & (CV.model == m_name)].set_index("fold")["PR-AUC"]).sum()) for m_name in MODELS}
worse = [f"{m} {k_}" for m in nh.index for k_ in nh.columns if nh.loc[m, k_] < 0]
print(f"\nNO-HARM: current ({VERSION}) minus reference ({REFERENCE_NAME}), 4-fold; PR-AUC better on folds: {wins}")
print(nh.round(4).to_string())
print("all metrics equal or better" if not worse else f"WORSE on: {', '.join(worse)}")

p_best = OOF[("current", BEST)]
per_day = pd.DataFrame([{"scoring day": s_, "rows": int(m_.sum()), "churn %": 100 * y[m_].mean(),
                         **scores(p_best[m_], y[m_], sday[m_])} for s_ in sorted(set(sday)) for m_ in [sday == s_]]
                       ).set_index("scoring day")
print(f"\nCurrent model ({BEST}) by scoring day, out-of-fold:")
print(per_day.drop(columns="within-day PR-AUC").round(3).to_string())

# ---- run log: one row per set and model (only reached when everything above finished) ----
log_rows = []
for (role, m_name) in FOURFOLD.index:
    log_rows.append({"run_at": pd.Timestamp.now(tz="Asia/Kolkata").strftime("%Y-%m-%d %H:%M"), "version": VERSION, "change": CHANGE,
                     "cohort": COHORT_TAG, "data_end": f"{DATA_END:%Y-%m-%d}", "role": role, "features": LABEL[role],
                     "blocks": ", ".join(CURRENT_BLOCKS if role == "current" else REFERENCE_BLOCKS if role == "reference" else []),
                     "model": m_name, "n_features": len(SETS[role]), "rows": len(data), "churners": int(y.sum()),
                     "best": role == "current" and m_name == BEST,
                     **{f"4-fold {k_}": v for k_, v in FOURFOLD.loc[(role, m_name)].items()},
                     **{f"held-out {k_}": v for k_, v in HELDOUT.loc[(role, m_name)].items()}})
new = pd.DataFrame(log_rows)
old = pd.read_csv(RUN_LOG, dtype={"data_end": str}) if os.path.exists(RUN_LOG) else pd.DataFrame()
RUN_LOG_DF = pd.concat([old, new], ignore_index=True).drop_duplicates(["cohort", "version", "data_end", "role", "model"], keep="last")
try:
    RUN_LOG_DF.to_csv(RUN_LOG, index=False)
    print(f"\nlogged: {RUN_LOG} ({len(RUN_LOG_DF):,} rows, versions: {', '.join(RUN_LOG_DF['version'].unique())})")
except Exception as err:
    print(f"\nrun log NOT saved ({err}); RUN_LOG_DF is in memory")

# COMMAND ----------

# =============================================================================
#  MLFLOW: log this run (readable in Databricks: open churn_15d_experiment in this folder)
#    one run per run of this notebook, named "<VERSION> | data to <date>"; tags: version, change, cohort
#    11 metrics only, numbered so they show in this order (current model, best model type, 4-fold):
#      1_pr_auc  2_roc_auc  3_within_day_pr_auc  4_precision_top10  5_recall_top10  6_accuracy_top10
#      7_precision_top5  8_recall_top5  9_accuracy_top5   (precision / recall / accuracy in %, riskiest 10% / 5% flagged)
#      gain_pr_auc_vs_reference = current minus the previous version, same data (like for like)
#      no_harm_pass             = 1 if the best model is equal or better than the previous version on all 9 metrics
#    detail (every model type and feature set, 4-fold and held-out; per scoring day) is attached as all_scores.csv and
#    per_scoring_day.csv, and kept in the CSV run log
# =============================================================================
HEADLINE = {"1_pr_auc": "PR-AUC", "2_roc_auc": "ROC-AUC", "3_within_day_pr_auc": "within-day PR-AUC",
            "4_precision_top10": "top 10% precision %", "5_recall_top10": "top 10% recall %", "6_accuracy_top10": "top 10% accuracy %",
            "7_precision_top5": "top 5% precision %", "8_recall_top5": "top 5% recall %", "9_accuracy_top5": "top 5% accuracy %"}
try:
    import mlflow
    mlflow.set_experiment(MLFLOW_EXPERIMENT)
    with mlflow.start_run(run_name=f"{VERSION} | data to {DATA_END:%d-%b-%Y}") as ml_run:
        mlflow.set_tags({"version": VERSION, "change": CHANGE, "cohort": COHORT_TAG})
        mlflow.log_params({"data_end": f"{DATA_END:%Y-%m-%d}", "best_model": BEST, "blocks": ", ".join(CURRENT_BLOCKS),
                           "reference": REFERENCE_NAME, "final_rows": len(data), "churners": int(y.sum())})
        mlflow.log_metrics({k_: float(FOURFOLD.loc[("current", BEST), m_]) for k_, m_ in HEADLINE.items()})
        mlflow.log_metrics({"gain_pr_auc_vs_reference": float(nh.loc[BEST, "PR-AUC"]), "no_harm_pass": float((nh.loc[BEST] >= 0).all())})
        detail = pd.concat({"4-fold": FOURFOLD, "held-out": HELDOUT}, names=["score"]).reset_index()
        mlflow.log_text(detail.round(5).to_csv(index=False), "all_scores.csv")
        mlflow.log_text(per_day.round(5).to_csv(), "per_scoring_day.csv")
    print(f"MLflow: '{VERSION} | data to {DATA_END:%d-%b-%Y}' logged to {MLFLOW_EXPERIMENT} with 11 metrics "
          f"(details in all_scores.csv)")
except Exception as err:
    print(f"MLflow logging skipped ({type(err).__name__}: {err}); the CSV run log still has this run")

# COMMAND ----------

# =============================================================================
#  SUMMARY CHART: current vs reference vs baseline (best model type), 4-fold
# =============================================================================
import matplotlib.pyplot as plt
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
COL = {"baseline": "#c9c8c2", "reference": "#86b6ef", "current": "#eb6834"}
panels = [("PR-AUC", 1), ("ROC-AUC", 1), ("top 10% precision %", 0.01), ("top 10% recall %", 0.01), ("top 10% accuracy %", 0.01)]
fig, axes = plt.subplots(1, len(panels), figsize=(17, 3.6), facecolor=SURFACE)
for ax, (m_, scale) in zip(axes, panels):
    vals = [FOURFOLD.loc[(role, BEST), m_] for role in SETS]
    bars = ax.bar([LABEL[r_] for r_ in SETS], vals, color=[COL[r_] for r_ in SETS])
    for b_, v in zip(bars, vals):
        ax.text(b_.get_x() + b_.get_width() / 2, v, f"{v:.3f}" if scale == 1 else f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5)
    lo = min(vals) * (0.98 if "accuracy" in m_ else 0)
    ax.set_ylim(lo, max(vals) * 1.15 if "accuracy" not in m_ else 100)
    ax.set_title(m_, fontsize=10, color=INK, loc="left"); ax.tick_params(axis="x", labelsize=7.5, rotation=15)
    ax.set_facecolor(SURFACE); [ax.spines[s_].set_visible(False) for s_ in ["top", "right"]]
fig.suptitle(f"{VERSION} vs {REFERENCE_NAME} vs baseline, {BEST}, 4-fold (always 'no churn' accuracy {100 * (1 - y.mean()):.1f}%)",
             x=0.01, ha="left", color=INK)
fig.tight_layout(); plt.show()