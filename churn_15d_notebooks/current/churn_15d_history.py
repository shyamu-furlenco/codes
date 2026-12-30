# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_history: scores of every run, change log, feature dictionary
# MAGIC Read only: nothing here changes the model. Run the code cell to refresh the scores.
# MAGIC * **Scores of every run** (code cell): the numbers MLflow keeps for each run (11 up to v13, 15 from v14) of `churn_15d_model`, and a chart.
# MAGIC * **Change log:** every version, what changed, why, and its effect.
# MAGIC * **Reference:** how the feature table is built, who is scored, why the checkout facts are in, and the feature dictionary.

# COMMAND ----------

# =============================================================================
#  SCORES OF EVERY RUN (read from MLflow; nothing is recomputed). Sort or filter a column, or click "+" to chart
#    1_pr_auc .. 9_accuracy_top5 : the current model (best model type), 4-fold; precision / recall / accuracy in %
#    10_precision_top2 .. 13_recall_top1 : precision / recall calling only the riskiest 2% / 1% (from v14; blank before)
#    gain_pr_auc_vs_reference    : PR-AUC gained over the previous version on the same data
#    no_harm_pass                : 1 = no metric worse than the previous version
#    runs named "(before split)" were logged from the older notebook; blank = metric not tracked then
#    more detail per run (every model type and feature set, each scoring day, sanity checks): open churn_15d_experiment,
#    click a run, then Artifacts
# =============================================================================
import mlflow
import matplotlib.pyplot as plt
MLFLOW_EXPERIMENT = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/churn_15d_experiment"
runs = mlflow.search_runs(experiment_names=[MLFLOW_EXPERIMENT], order_by=["attributes.start_time ASC"])
metric_cols = sorted(c_ for c_ in runs.columns if c_.startswith("metrics."))
cols = ["tags.mlflow.runName", "tags.change", "params.data_end", "params.best_model", "params.final_rows"] + metric_cols
SCORES = (runs[[c_ for c_ in cols if c_ in runs]].rename(columns=lambda c_: c_.split(".")[-1])
          .rename(columns={"runName": "run"}).round(4))
print(f"{len(SCORES)} runs in {MLFLOW_EXPERIMENT}")
display(SCORES)

panels = [("1_pr_auc", "PR-AUC"), ("2_roc_auc", "ROC-AUC"), ("4_precision_top10", "precision, top 10% (%)"),
          ("5_recall_top10", "recall, top 10% (%)"), ("10_precision_top2", "precision, top 2% (%, from v14)")]
fig, axes = plt.subplots(1, len(panels), figsize=(18, 3.8), facecolor="#fcfcfb")
for ax, (k_, title) in zip(axes, panels):
    if k_ in SCORES:
        s_ = SCORES[["run", k_]].dropna()
        ax.plot(range(len(s_)), s_[k_], marker="o", color="#eb6834")
        ax.set_xticks(range(len(s_)), [r_.split(" |")[0] for r_ in s_["run"]], rotation=45, fontsize=7)
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_facecolor("#fcfcfb")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
fig.suptitle("Current model across runs (best model type, 4-fold). From v9 the label waits 30 days, so v9+ is not "
             "comparable with v8 and earlier (see the change log)", x=0.01, ha="left", fontsize=10)
fig.tight_layout(); plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Change log: what changed and what it did to the metrics
# MAGIC Newest last. **Best model** = the highest held-out PR-AUC in that run. **Within-day PR-AUC** (from v7) = PR-AUC inside each scoring day, averaged: the calendar cannot raise it, so it shows real gains. Random = the base rate (about 2.6%).
# MAGIC Numbers within one row come from the same run. Rows from different days are on slightly different data (the data
# MAGIC date moves), so read small differences (about ±0.005 PR-AUC) as noise. Every run of
# MAGIC `churn_15d_model` is also logged to MLflow (scores table above).
# MAGIC
# MAGIC | Version | Date | What changed | Best model | PR-AUC | ROC-AUC | Top 5% precision | Top 10% precision | Effect |
# MAGIC |---|---|---|---|---|---|---|---|---|
# MAGIC | v1 | 17-Nov | First run: return flow + dues features, **plus days since joining and renewal features** | (not saved) | 0.148 | 0.765 | – | – | starting point |
# MAGIC | v2 | 17-Nov | **Removed days since joining and renewal** (app behaviour only). 12 columns: used, events, events in the last 7 / 14 / 30 days, days since last (return flow and dues) | logistic regression | 0.084 | 0.675 | – | 10.1% | ▼ **-0.064 PR-AUC**: days since joining carried a lot, because churn rises from 1.0% on day 15 to 7.7% on day 75 |
# MAGIC | v3 | 17-Nov | 8 period counts (last 7 days, 8-14, 15-30, over 30 days ago) | – | – | – | – | – | no saved results (replaced before it was run) |
# MAGIC | v4 | 18-Nov | 4 columns: events + days since last, for return flow and dues (overlapping columns dropped) | logistic regression | 0.084 | 0.680 | 13.3% | 10.6% | = same as v2 with a third of the columns; dues adds nothing |
# MAGIC | v5 | 19-Nov | **+ return depth**: deepest return step before the scoring day + days since it was reached | gradient boosting | **0.104** | 0.680 | **15.2%** | 10.6% | ▲ **+0.020 PR-AUC** vs the same run's baseline (0.084); 4-fold mean 0.090 → 0.106, better on 4 / 4 folds; top 5% +1.6 points; top 10% flat |
# MAGIC | v6 | 19-Nov | **+ service requests** (optional block, switch `USE_SERVICE_REQUESTS`): product concerns submitted, still open, service required, replacement, reopened, days since the last one | gradient boosting | **0.113** (4-fold 0.112) | 0.686 | 15.3% (4-fold 16.2%) | 10.7% (4-fold 11.6%) | ▲ **+0.009 PR-AUC** vs v5 in the same run; 4-fold +0.006 (gradient boosting) / +0.008 (logistic regression), better on 4 / 4 folds. A recent concern LOWERS risk: among return-flow visitors, those with a concern churn about half as often. Fixed 19-Nov: a concern cancelled after submission now counts as closed; every concern that went SURVEY_RESPONSE_AWAITED -> CANCELLED (abandoned draft) is removed, even if submitted afterwards (none such in this cohort's model rows, so no metric change). Local test on warehouse data; the run log has the notebook's own numbers |
# MAGIC | test | 19-Nov | Return-flow use in M1 → M2 → M3 (month pattern) | – | +0.024 pooled, **+0.000 within-day** | – | – | – | **Not added.** The month flags reveal the scoring day (M3 can only be seen on day 75) and churn rises 1% → 8% from day 15 to 75. With the day itself in the model the pattern adds nothing; measured backwards from the scoring day it adds nothing either |
# MAGIC | v7 | 19-Nov | **+ days since joining, checkout facts, upsell orders** (3 optional blocks) | gradient boosting | **0.199** (4-fold 0.188) | 0.781 | 19.0% (4-fold 20.1%) | 12.9% (4-fold 13.5%) | ▲ vs v6, 4-fold: PR-AUC 0.112 → 0.188, **within-day 0.108 → 0.138**, ROC 0.693 → 0.780, top 5% 16.2% → 20.1%, top 10% 11.6% → 13.5%; no-harm check: every metric equal or better for both models. Days since joining = closeness to the day-91 lock-in end (pooled +0.037, within-day +0.004); checkout facts (within-day +0.020) and upsell orders (+0.007) are real customer differences. Local test; the run log has the notebook's own numbers |
# MAGIC | v7.1 | 20-Nov | **Checked every order rule**: orders, items and upsells count on scoring day S only if not cancelled before S (state today no longer used); cancelled upsells drop out from the day they were cancelled (490 of 2,733, most the same day); delivery slot, early delivery and autopay flags removed (no signal) | gradient boosting | 0.197 (4-fold 0.187) | 0.780 | 19.1% (4-fold 20.1%) | 12.6% (4-fold 13.4%) | = v7 within noise (PR-AUC -0.001, within-day -0.001, ROC +0.001): v7's tiny extra came partly from using today's state. Still better than v6 on every metric (no-harm check). Your 20-Nov run of v7 confirmed: held-out PR-AUC 0.199, ROC 0.785, within-day 0.136 |
# MAGIC | v8 | 20-Nov | **+ app behaviour** (optional block, switch `USE_APP_BEHAVIOUR`): autopay / renewal pages, tenure extension, shopping (6 features), chosen with the **event screen** (churners vs non-churners on about 320 MoEngage events, before the scoring day) | gradient boosting | 4-fold **0.201** (local test) | 0.791 | 4-fold 21.0% | 4-fold 13.8% | ▲ vs v7.1 (4-fold, gradient boosting): PR-AUC 0.187 → 0.201, **within-day 0.137 → 0.151**, ROC 0.781 → 0.791, top 5% 20.1% → 21.0%, top 10% 13.4% → 13.8%; 4 / 4 folds, no metric worse, both models. Product-issue pages, UNLMTD pages, app opens, app-review prompt and SMS Sent were tested and left out. Local test; the run log and the "value of each block" table have the notebook's own numbers |
# MAGIC | v8.1 | 20-Nov | Tracking only: recall and accuracy added to every result, the 4-fold check, the no-harm check and the run log | – | – | – | – | – | no model change. **Your 20-Nov run confirmed v8** (data to 19-Nov, 4-fold gradient boosting): PR-AUC 0.203 vs 0.192 without the app block, within-day 0.150 vs 0.136, ROC 0.793 vs 0.784, top 10% precision 14.0% vs 13.7% |
# MAGIC | v9 | 20-Nov | **Review fixes**: who is scored decided only from what is known on day S (open return requests), 15-day windows on every scoring day (day 75 no longer runs to day 90), labels final only 30 days after the window (pending pickups), app events only if exported before S, concern open/closed from the last change before S, join_items matched per scoring day, best model by unrounded 4-fold PR-AUC; new selection-check and out-of-time cells | gradient boosting | see effect | – | – | – | **Like for like** (all fixes except the 30-day wait, same rows as v8; 4-fold GB): PR-AUC 0.201 → 0.194, within-day 0.151 → 0.146, ROC 0.791 → 0.787, top 5% precision / recall 21.0% / 38.0% → 20.3% / 37.9%, top 10% precision / recall 13.8% / 49.8% → 13.3% / 49.4%, accuracy within 0.1 point. The small drop is v8's optimism removed, mostly day 75 losing day-90 requests (day-75 base rate 7.83% → 7.11%). **Selection check**: blocks chosen on training customers only score 0.191 vs 0.194 (within-day 0.146 vs 0.146); every fold keeps days since joining, checkout facts and app behaviour, and all 15 app events pass on training data alone, so v8's gains did not come from peeking. **With the 30-day wait (official from v9)** only days 15-60 have final labels today (46,713 rows, no day-75 rows): GB PR-AUC 0.083, LR 0.091, top 10% precision ~6%. Not comparable with earlier rows (different, harder rows: 1.3-1.9% churn). Day-75 rows become final by about 28-Dec-2026 |
# MAGIC | v9 run | 23-Nov | **Your run, data to 22-Nov** (complete: model, selection and out-of-time cells). From now on the run log only saves a run if the model cell finished in that run (guard) | logistic regression (all blocks) | 4-fold **0.098** (GB 0.094) | 0.715 | 4-fold 10.9% (recall 32.4%) | 4-fold 6.8% (recall 40.6%) | Official numbers on final rows only (days 15-60, 50,950 rows, 1.7% churn vs 2.8% before). Versus your v8.1 run (4-fold, GB): PR-AUC 0.203 → 0.094, within-day 0.150 → 0.106, ROC 0.793 → 0.714, top 10% precision / recall 14.0% / 49.7% → 6.5% / 38.4%, top 10% accuracy 89.98% → 89.61% ('no churn' baseline 97.2% → 98.3%). **Not a worse model**: on the same scoring days (held-out) v9 equals or beats v8.1 (day 15 0.053 vs 0.053, day 30 0.121 vs 0.110, day 45 0.099 vs 0.084); the drop is day 75 (PR-AUC 0.346, 7.9% churn, the easiest day) and most of day 60 not being final yet. Selection check: blocks chosen on training customers only 0.094 vs full 0.094. App behaviour still adds most (+0.011 / +0.010, 4/4 folds); days since joining adds little until day-75 rows are final |
# MAGIC | v10 | 24-Nov | **Second review fixes**: (1) a submission hides a day's return steps only once it was exported before S; (2) eligibility now drops items that left the customer (picked up, swapped, bought, relocated, cancelled) and counts a return request only from its first PENDING state (51 return items were never placed); (3) event screen uses the first day an event was both done and exported, the selection check re-screens ALL events inside each fold, the out-of-time check is frozen (dated snapshot + spec) and cut-off aware (training labels as known at the cut-off, test rows scored after it); (4) label flips measured and still-pending full returns kept out of final labels; (5) abandoned drafts and deletions applied as of each scoring day; (6) scorecard, per-day table and lift chart use out-of-fold scores of all customers, the run-log guard is set at the very end of the model cell, odds explained per SD of the log-scaled input | logistic regression | 4-fold 0.102 (GB 0.100) | 0.717 | 4-fold 11.1% | 4-fold 6.9% (recall 40.6%) | **Same data, v9 vs v10** (local, data to 23-Nov): LR identical (0.102 / within-day 0.114 / ROC 0.717), GB 0.097 → 0.100: no real change, the fixes are correctness only. Measured: labels already final 14 days ago that changed since: 1 of 37,322 (0.003%); unresolved full returns: 1 row; submissions exported after S: 3 cases; eligible rows 77,582 → 77,554; deleted concerns: 0. Honest selection check: blocks chosen on training customers only score 0.089 vs 0.100 for the full model (the training-only choice drops days since joining in 3 of 4 folds while days 60-75 are not final), so 0.100 is an upper estimate until the out-of-time test; autopay events do not pass the in-fold screen on today's early-day rows |
# MAGIC | v10 split | 24-Nov | **Notebook split** into churn_15d_config / _features / _model / _validation / _history / _analysis (folder churn_15d); no model change. From here every run of churn_15d_model logs all metrics (4-fold and held-out) for baseline, reference and current to churn_15d_run_log.csv; the code cell above shows them | – | – | – | – | – | no change: same code, reorganised |
# MAGIC | v10.1 | 25-Nov | **Three notebooks instead of six, MLflow only.** `churn_15d_model` (settings, data and features, sanity checks, results; logs 11 numbers per run to MLflow), `churn_15d_checks` (optional deep checks and one-off analysis; runs the model notebook without logging) and `churn_15d_history` (this one). Removed: the config, features, validation and analysis notebooks (merged into these), the CSV run log and the per-run feature-table file (MLflow keeps every run; the v10 run holds the old CSV log as a file), and the `USE_*` switches (one switch now: `CURRENT_BLOCKS` in Settings). New: a sanity-check cell (13 PASS / WARN / FAIL checks); a run with a FAIL is not logged | – | – | – | – | – | no model change: same features, models and scores |
# MAGIC | v11 | 26-Nov | **Weekly scoring: days 14, 21, ... 84** (was 15, 30, 45, 60, 75), same 15-day horizon, after an external review (signals between checkpoints were missed; last-minute catches counted like early ones; day-90 requests fell outside every window). New **alert simulation** in the results: riskiest 10% per 15 days (4.7% per week), then churners reached and days of notice. Day 7 tested and left out (2% of its calls reach a churner). A separate 90-day model tested on July joiners and not added (ROC 0.61 vs 0.60) | logistic regression | 0.112 (rows not comparable with v10: other scoring days) | 0.731 | 12.0% | 7.4% | Local test, same calls (Jul+Aug, 2,974 churners): **churners warned >= 7 days ahead 18.9% -> 24.3%**, median notice 6 -> 8 days, churners reached 41.7% -> 41.0% (same). Day-90 requests now counted (day-84 window). Precision / recall per scoring day unchanged within 1-2 points |
# MAGIC | v11.1 | 27-Nov | **No-model benchmarks in the results and chart**: random (no information) and a simple rule (customers sorted by the deepest return step reached, then by how recently: what the team could do without a model). The old "baseline" set (return-page + dues counts, the v4 model) is renamed **first model (v4)**: it scores about the same as the simple rule. The chart now shows random / simple rule / previous version / current | – | – | – | – | – | no model change: the gap between the simple rule and the current model is what the model adds |
# MAGIC | v11.1 | 27-Nov | `churn_15d_checks` tidied: the one-off findings (churners and return events before the request, return-flow funnel) removed; they never fed the model. Code kept in git (churn_15d_notebooks/retired_2026-11-25/churn_15d_analysis.py) | – | – | – | – | – | no model change |
# MAGIC | v12 | 01-Dec | **+ payment health** (autopay mandate active / switched off, failed and expired rent payments, days since the last rent payment; gringotts payments service, all as of the scoring day). The previous version in the results and chart is now **v11.1**. Three blocks were tested against v11.1 (pass rule set before testing: within-day PR-AUC better on >= 3 of 4 folds and no metric worse for the best model): **payment health** gradient boosting better on 4/4 folds on August and on July + August, PR-AUC +0.003 to +0.004, ROC +0.005 to +0.010, top 10% recall +0.3 to +0.6 points; logistic regression neutral to mixed (August within-day -0.001). **Return attempts** (cancelled return requests, accepted retention offers) and **chatbot** (leave / problem / billing menu clicks, handovers) did not pass: too rare (0.2-0.4% of rows) and mixed, chatbot data only from 19-Aug. Their code is in git: churn_15d_notebooks/tested_not_added/ | gradient boosting (live run) | – | – | – | – | small gain; **exit test**: if your run's no-harm line shows WORSE for the best model, remove "payment health" from CURRENT_BLOCKS |
# MAGIC | v12.1 | 01-Dec | **Payment health removed.** Your run (data to 30-Nov, 119,197 rows, same data as v11.1): gradient boosting (best model) PR-AUC 0.144 -> 0.141, within-day 0.172 -> 0.169, top 5% precision 14.8% -> 14.2%, top 10% precision 9.4% -> 9.3%; better on only 1 of 4 folds (logistic regression slightly better, but not the best model). The small gain in the local test (data to 23-24 Nov) was noise. Model back to v11.1; code in git churn_15d_notebooks/tested_not_added | gradient boosting | 0.144 (v11.1) | 0.758 | 14.8% | 9.4% | back to v11.1 |
# MAGIC | test | 02-Dec | **Return-flow dynamics (external review ideas 1-4), not added.** Tested on top of v11.1 on July + August joiners, data to 30-Nov (305,859 rows), 12 folds (3 splits x 4) plus train-July / test-August; pass rule fixed beforehand (both models, >= 9 of 12 folds, gain > 2x the noise of random features = 0.0010, out-of-time better). Recent counts (7/14/30 days): within-day +0.0009 LR / +0.0001 GB. Spike in the last 7 days: -0.0001 / -0.0005. Recent depth (deepest step last 7/14 days, latest step): +0.0002 / -0.0008. Visit pattern (active days, gap between visits): +0.0011 / +0.0009 but out-of-time -0.0026 for GB. None passed: the model's return recency and depth features already carry this. Payment outcomes and portfolio changes (ideas 5, 7) were already tested (v12, 25-Nov) | – | – | – | – | – | no change |
# MAGIC | v13 | 02-Dec | **Trained on July + August 2026 joiners** (was August only; MoEngage data covers July from 27-Jun). Same features, models and scoring days. Fair test on the SAME August test rows (data to 30-Nov, 8 folds): gradient boosting PR-AUC 0.144 -> 0.153 (7/8 folds), within-day 0.171 -> 0.181, ROC 0.757 -> 0.769, top 5% precision / recall 14.5% / 34.8% -> 15.0% / 35.8%, top 10% 9.4% / 44.7% -> 9.6% / 46.0%; logistic regression PR-AUC +0.007 (8/8). Run numbers from v13 on cover both months (305,859 final rows, 8,289 churners), so they are not comparable with v12.1 and earlier | gradient boosting | 0.200 (Jul+Aug run) | 0.801 | 20.5% | 13.6% | ▲ about +6% PR-AUC on the same customers |
# MAGIC | test | 02-Dec | **Model settings re-tuned, no change.** Chosen on July joiners only (8 gradient-boosting and 3 logistic-regression settings), confirmed on August test customers (8 folds) and train-July / test-August. Best July setting (min 200 rows per leaf, +0.002 on July) was worse on August: PR-AUC 0.1530 -> 0.1523 (3/8 folds), within-day -0.0009, out-of-time -0.003. Bigger trees (31 / 63 leaves) and learning rate 0.1 were worse; logistic regression C 0.1 / 1 / 10 identical. Current settings kept | – | – | – | – | – | no change |
# MAGIC
# MAGIC ### Metric tracker: every version, same data and same code (4-fold mean, gradient boosting)
# MAGIC Recomputed 20-Nov on one dataset (data to 18-Nov) so the versions compare like for like. Precision / recall / accuracy are at
# MAGIC the riskiest 5% and 10% of rows flagged as churners. Accuracy of always saying "no churn" = **97.23%**: accuracy at a list
# MAGIC size is lower by design (it flags far more rows than churn), so read it only as up or down between versions.
# MAGIC
# MAGIC | Version | Features | PR-AUC | Within-day PR-AUC | ROC-AUC | Top 5%: precision / recall / accuracy | Top 10%: precision / recall / accuracy |
# MAGIC |---|---|---|---|---|---|---|
# MAGIC | v4 (return flow + dues) | 4 | 0.090 | 0.096 | 0.680 | 14.3% / 25.9% / 93.66% | 11.3% / 40.8% / 89.50% |
# MAGIC | v5 (+ return depth) | 6 | 0.106 | 0.105 | 0.682 | 15.8% / 28.6% / 93.82% | 11.3% / 40.8% / 89.49% |
# MAGIC | v6 (+ service requests) | 12 | 0.113 | 0.108 | 0.693 | 16.2% / 29.2% / 93.85% | 11.6% / 41.8% / 89.55% |
# MAGIC | v7.1 (+ join days, checkout facts, upsells) | 23 | 0.187 | 0.137 | 0.781 | 20.1% / 36.4% / 94.24% | 13.4% / 48.3% / 89.91% |
# MAGIC | **v8 (+ app behaviour)** | **29** | **0.201** | **0.151** | **0.791** | **21.0% / 38.0% / 94.33%** | **13.8% / 49.8% / 89.98%** |
# MAGIC | test | 03-Dec | **Kapture support tickets (groot.kapture_tickets), not added.** Matched to customers by phone / email inside Databricks (all 34,263 Jul+Aug joiners matched uniquely; 33,939 tickets; 38% of customers have one). Features before the scoring day: count, days since last, return / service / delivery / billing / escalation tickets. Strict test (12 folds, both models, train-July / test-August): both models better on 9/12 folds, every metric slightly up, out-of-time +0.002, but within-day gain +0.0009, below the bar (0.0010 = 2x noise): about +0.1 point of PR-AUC. Tickets do not reach the silent churners (22.8% of silent churners vs 24.6% of silent stayers have one). Return-intent tickets: 9.8% churn vs 2.6%, but 1.1% of rows | – | – | – | – | – | no change (closest near-miss so far) |
# MAGIC | test | 03-Dec | **SurveySparrow NPS (groot.surveysparrow_answers / _responses), not added.** Only survey: furlenco_nps (0-10 score, 'liked most', 'could be better'). Matched by fur_id (upper-case) to every cohort customer; 51% answered at least once. Features before the scoring day (created_at to IST): answers, last score, detractor / passive / promoter, days since, complaint area. Churn: detractors 3.3% vs promoters 2.6% vs no answer 2.7%; churners answer as often as stayers (44.0% vs 43.9%). Strict test: within-day -0.0003 to +0.0002, 5-8 of 12 folds, same as random features | – | – | – | – | – | no change: no signal |
# MAGIC | test | 03-Dec | **45-day target (request within 45 days of joining) and onboarding features, not adopted.** Jul+Aug joiners: 3.2% churn within 45 days (1,091; 201 before day 14). Model scored on days 14-42 for 'request between today and day 45': PR-AUC 0.085 (LR), top 10% precision 6.0%, recall 38%, lift 3.8x; one day-14 score: top 1% 19.2% precision, top 10% 6.9%. Onboarding features (onboarding-issue tickets, delivery reschedules, waiting for stock, items pending, first-week service requests) tested strictly on this target: none passed (LR within-day -0.004 to 0.000, GB about 0.000; noise 0.0019). Onboarding problems go with LOWER churn (bigger orders); days 14-45 churners leave mostly for moving (44%) and low usage (15%) | – | – | – | – | – | no change |
# MAGIC
# MAGIC Every step raised every metric except one: v5's top-10% numbers dipped slightly (precision 11.32% → 11.29%, within noise), because return depth helps the top 5% only.
# MAGIC
# MAGIC **Tested, not added (local test on warehouse data, 19-Nov):** the scoring day as a feature lifts 4-fold PR-AUC to 0.135
# MAGIC (baseline) / 0.139 (with depth) and top 5% precision to about 19%. Not added: it is not app behaviour (see v1 → v2).
# MAGIC
# MAGIC **Data facts behind the ceiling (19-Nov, data to 18-Nov):** of 2,178 churners, 709 (32.6%) fired no return event before
# MAGIC the day of their request (638 only in the request session itself, 71 none at all), so no return-flow feature can rank
# MAGIC them early. See the churner cell under the app-events cell.
# MAGIC | test | 02-Dec | **Precision focus: how the call list is cut** (no model change, v13 scores). One cutoff over all scoring days instead of the riskiest x% of each day | gradient boosting | – | – | – | – | Top 10% per day 11.5% precision → **one cutoff, riskiest 2%: 31.7% (recall 23.4%); riskiest 1%: 40.1% (recall 14.8%)**; out-of-time (train July, test August) 24.0% / 31.6%. One cutoff beats per-day cutting at the same number of calls (higher precision AND recall): per-day cutting forces calls onto day-14/21 customers who rarely leave. Averaging logistic regression and gradient boosting adds nothing |
# MAGIC | test | 02-Dec | 10 behaviour groups from the churner-vs-stayer comparison (FAQ / dispute, buy-out pricing, renewal offers, bundle break, autopay switched off, refunds list, renewal tenure / summary, autopay accepted, plan merge, care add-on), strict 12-fold test judged on precision of the riskiest 2% (one cutoff) | – | – | – | – | – | Alone, only bundle break passes; FAQ / dispute, renewal offers, refunds, autopay accepted, plan merge and care add-on add nothing. As of the scoring day they are rare (buy-out pricing in 2.9% of churn rows) and overlap with the return flow. Together they help by **removing false alarms**: return-flow customers who are also renewing, pricing a buy-out or splitting a bundle (only 16% leave in 15 days) drop out of the top list; those with autopay switched off come in. The best 4 groups (8 features) do as well as all 10 (20 features) → v14 |
# MAGIC | **v14** | 02-Dec | **+ account actions block** (8 features): renewal commitment, bundle break, buy-out pricing, autopay switched off. **Metrics now include precision / recall for the riskiest 1% and 2%** (one cutoff) | gradient boosting | local 0.208 (v13 0.200) | local 0.804 | local 20.8% | local 13.9% | Local run of this notebook (July + August joiners, data to 30-Nov, 4-fold): all 13 checks PASS; **riskiest 2% precision 31.6% → 32.4%, riskiest 1% 40.0% → 40.8%**, top 10% recall 50.3% → 51.1%; every metric equal or better, PR-AUC better on 4 / 4 folds for both models. Strict 12-fold test: better on 11 / 12 (gradient boosting) and 12 / 12 (logistic regression) folds; out-of-time riskiest 2% 24.0% → 25.3%. Replace with the live run's numbers after the first Databricks run |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## How the feature table is built (July + August 2026 joiners)
# MAGIC
# MAGIC **Question:** from what a customer has done so far (app use, service requests, orders), will they place the request to leave in the **next 15 days**?
# MAGIC
# MAGIC **Every model feature is explained in the feature dictionary at the end.**
# MAGIC
# MAGIC ### Rows, label and features
# MAGIC * **Customers:** first rental item delivered or activated in July or August 2026 (August only up to v12.1), with a MoEngage id.
# MAGIC * **Scoring days:** every customer is checked **every week, on days 14, 21, ... 84** after joining (v11; up to v10.1 days 15, 30,
# MAGIC   45, 60, 75), giving one row per check, as
# MAGIC   long as on that day they still hold an item not covered by an open return request (known on the day; v9).
# MAGIC * **Label `churn_next15`:** 1 if the churning request (the one behind the first FULL pickup) falls on days S to S+14:
# MAGIC   15 days on every scoring day. Windows don't overlap, so every churner is counted at most once.
# MAGIC * **Features:** only what happened **before** the scoring day (app events, service requests, orders). "When" is counted back
# MAGIC   from the scoring day, never from the request date, because that date doesn't exist for customers who stay.
# MAGIC * **`label_final`:** the window ended at least **30 days** before the data date. A request only shows once its FULL pickup
# MAGIC   is done (median 6 days later, 99% within 24), so younger labels could still change. Only final rows train and test.
# MAGIC
# MAGIC **Example, scoring day 30:** Asha used the return flow on day 27, so `return_flow_days_since_last` = 3. Ravi used it on
# MAGIC day 10, so it is 20. Meena never used it, so it is 999. The model then predicts whether each places the request on days 30-44.
# MAGIC
# MAGIC ### Feature blocks
# MAGIC Each group of extra features (service requests, days since joining, checkout facts, upsell orders, app behaviour, account
# MAGIC actions) is built
# MAGIC by its own cell in `churn_15d_model`. Which blocks the model uses is set in one place, `CURRENT_BLOCKS` in the Settings
# MAGIC cell: to drop a block, remove its name there and run again. `churn_15d_checks` measures each block's value on top of the others.
# MAGIC
# MAGIC **Caveats:** only about 2,000 churners, so the test numbers are noisy. The churn rate per row is low (about 1-5%), so
# MAGIC judge the model by **lift** (times better than random), not raw precision. The model learns from July and August joiners (v13); later cohorts are tested with the out-of-time check in `churn_15d_checks`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Who is scored on each day (eligibility, v9)
# MAGIC A customer gets a row on scoring day S only if, **on that day**, they still hold at least one item delivered before S that
# MAGIC has not left their hands (picked up, swapped, bought, relocated or cancelled before S) and is not covered by a return
# MAGIC request **placed** before S (first PENDING state; not cancelled before S). Everything in this rule is known
# MAGIC on day S, so a live run can apply it too. Before v9 the rule used the customer's eventual churn decision, which a live
# MAGIC run cannot know.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Why the checkout facts and upsells are in the model
# MAGIC Churn in the next 15 days by each fact (August-2026 joiners, all scoring days with a final label, data to 18-Nov-2026, v7.1 rules). `churn_15d_checks`
# MAGIC recomputes this table from the live data ("[checkout facts]" in its feature-group section).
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

# MAGIC %md
# MAGIC ## Feature dictionary: every column the model uses (37 features, v14)
# MAGIC One row per customer per **scoring day S** (every week: 14, 21, ... 84 days after joining). Every feature is measured **as of S**:
# MAGIC only what happened **before day S** counts, so the model never sees the future.
# MAGIC
# MAGIC **Rules that apply to every feature**
# MAGIC * **Customer:** first FURLENCO_RENTAL item (not cancelled) delivered or activated in July or August 2026, with a MoEngage id.
# MAGIC * **Joining day (day 0):** the earliest delivery or activation date of the customer's rental items.
# MAGIC * **Days:** India time (IST) calendar days after joining. "Before S" = days 0 to S-1. App events also must have been
# MAGIC   exported by MoEngage before S (as a live run would see them).
# MAGIC * **Who has a row:** on day S the customer still holds an item (not picked up, swapped, bought, relocated or cancelled) that is not covered by a placed, uncancelled return request (eligibility cell).
# MAGIC * **Cancelled things:** an order, item or concern counts on day S only if it was not cancelled **before** S. Today's
# MAGIC   state is never used, because it may have changed after S.
# MAGIC * **Never happened:** counts are 0. "Days since" columns are 999. Before modelling, "days since" is capped at 120 and
# MAGIC   every column is log-scaled.
# MAGIC
# MAGIC ### 1. Return-flow use (MoEngage app events)
# MAGIC | Feature | What it means | How it is calculated | Example |
# MAGIC |---|---|---|---|
# MAGIC | `return_flow_events` | How many times the customer used the in-app return pages before S | Count of these MoEngage events on days 0..S-1: Return Products Screen Opened, Return Products Proceed Clicked, Return Reason Selected, Returns PSMT Pop Up Displayed, Returns PSMT Pop Up Clicked | 26 = fired 26 return-page events before S |
# MAGIC | `return_flow_days_since_last` | How recently they last used the return pages | S minus the last day with one of those events (1 = the day before S; 999 = never) | 1 = visited yesterday (high risk) |
# MAGIC | `return_deepest_step` | How far into the return flow they got | Highest step reached on days 0..S-1: 1 opened the return screen / PSMT pop-up, 2 selected items, 3 selected a reason, 4 saw the retention pitch, 5 declined the offers or reached the pickup quote / slot. Days on which they **submitted** a return are left out once that submission was exported before S (0 = never) | 5 = turned down the retention offers |
# MAGIC | `return_days_since_deepest` | How recently they reached that deepest step | S minus the last day that deepest step was reached (999 = never) | 3 = reached it 3 days before S |
# MAGIC
# MAGIC ### 2. Dues pages (MoEngage app events)
# MAGIC | Feature | What it means | How it is calculated | Example |
# MAGIC |---|---|---|---|
# MAGIC | `dues_events` | How often they looked at outstanding dues / payment | Count of Outstanding Settlements Page Opened, Pay Now Button Clicked, Outstanding Payment Failed on days 0..S-1 | 4 |
# MAGIC | `dues_days_since_last` | How recently they did | S minus the last day with a dues event (999 = never) | 999 = never |
# MAGIC
# MAGIC ### 3. Service requests (product concerns the customer raised)
# MAGIC Source: SMS `product_concerns` + their state changes (`state_transitions`, PRODUCT_CONCERN). A concern counts from the day
# MAGIC it was **submitted** (reached UNDER_REVIEW). Abandoned drafts (SURVEY_RESPONSE_AWAITED → CANCELLED) are removed entirely.
# MAGIC
# MAGIC | Feature | What it means | How it is calculated | Example |
# MAGIC |---|---|---|---|
# MAGIC | `concern_submitted` | Problems the customer reported about a rented product | Concerns submitted before S | 2 = washing machine + office chair |
# MAGIC | `concern_days_since_last` | How recently they reported one | S minus the day of the last submitted concern (999 = never) | 10 |
# MAGIC | `concern_open_at_S` | Reported problems still unresolved on day S | Submitted concerns not closed (ADDRESSED, REJECTED or CANCELLED) before S | 1 = one concern still open |
# MAGIC | `service_required` | Concerns that needed a technician visit | Concerns that reached SERVICE_REQUIRED before S | 1 |
# MAGIC | `replacement` | Concerns where the product had to be replaced | Concerns that reached REPLACEMENT_SUGGESTED or REPLACEMENT_REQUIRED before S | 1 |
# MAGIC | `concern_reopened` | Problems that came back after being closed | Concerns REOPENED before S | 0 |
# MAGIC
# MAGIC ### 4. Days since joining
# MAGIC | Feature | What it means | How it is calculated | Example |
# MAGIC |---|---|---|---|
# MAGIC | `days_since_joining` | How far into their rental the customer is | The scoring day S itself. Lock-ins end about day 91 for 99.6% of joiners, so risk peaks near day 75-90 | 77 |
# MAGIC
# MAGIC ### 5. Checkout facts (what the customer bought when joining)
# MAGIC Source: SMS `orders` (rental) and their items. **Joining orders** = orders placed on or before the joining day and not
# MAGIC cancelled before S. Amounts come from the order's checkout record, which does not change later.
# MAGIC
# MAGIC | Feature | What it means | How it is calculated | Example (customer 393115) |
# MAGIC |---|---|---|---|
# MAGIC | `join_items` | How many items the customer took when they started with us | Items in the joining orders, not cancelled before S | 3 (2 orders: 1 + 2 items) |
# MAGIC | `join_payable` | How much they paid at checkout (₹, incl. tax) | Sum of `payment_details.payable.total` over the joining orders | 4,058 |
# MAGIC | `join_discount` | Discount they received (₹) | Sum of `payment_details.discounts.total` over the joining orders | 702 |
# MAGIC | `join_discount_share` | How much of the basket was discount | join_discount ÷ (join_payable + join_discount) | 0.15 = 15% off |
# MAGIC | `join_volume_cft` | How bulky the delivery was (cubic feet) | Sum of `logistics_attributes_snapshot.totalVolumeInCft` over the joining orders | 161 (big items) |
# MAGIC | `src_ios` / `src_android` / `src_mweb` / `src_web` | Platform they ordered from | 1 for the platform (`source`) of the first joining order, 0 for the others (all 0 for an offline-store order) | src_ios = 1 |
# MAGIC
# MAGIC ### 6. Upsell orders
# MAGIC | Feature | What it means | How it is calculated | Example (customer 393115) |
# MAGIC |---|---|---|---|
# MAGIC | `upsell_orders_before_S` | Did they order more after joining? | Orders placed **after** the joining day and **before** S, and not cancelled before S. A cancelled upsell drops out from the day it was cancelled | Customer 393115: upsells placed on day 18 (cancelled the same day) and day 58 (cancelled day 59) → **0 on every scoring day**. Had the day-18 upsell been delivered: 0 on day 15, then 1 from day 30 |
# MAGIC
# MAGIC ### 7. App behaviour (MoEngage app events, added in v8)
# MAGIC Each family has two features: `<family>_events` = events on days 0..S-1, and `<family>_days_since_last` = S minus the last
# MAGIC day with one of its events (999 = never). Chosen with the event screen and kept because they raised the within-day PR-AUC.
# MAGIC
# MAGIC | Feature | What it means | Events counted | Example |
# MAGIC |---|---|---|---|
# MAGIC | `autopay_renewal_events`, `autopay_renewal_days_since_last` | Customer is on the monthly renewal / autopay pages: renewing month by month, often turning autopay down (more churn) | Autopay Pitch Denied, Autopay Pitch Opened, Renewal Summary autopay toggle, Renewal Success Page Opened, Renewal Payment Initiated | 3 events, last 5 days before S |
# MAGIC | `tenure_extension_events`, `tenure_extension_days_since_last` | Customer checks or changes their minimum tenure: committing for longer (less churn) | Min Tenure Check Opened, Min Tenure Check Dismissed, Min Tenure Check Proceeded, Tenure changed on bulk tenure | 1 event, 20 days before S |
# MAGIC | `shopping_events`, `shopping_days_since_last` | Customer is still shopping: browsing variants, adding to cart, ordering (less churn) | Product Added to Cart, Variant tapped, Order Summary Loaded, Offers and Discounts Applied, Order Placed, SFD Selection Success Screen Loaded | 0 events, 999 = never |
# MAGIC
# MAGIC ### Label and key columns (not model inputs)
# MAGIC | Column | Meaning |
# MAGIC |---|---|
# MAGIC | `user_id`, `acquired`, `scoring_day`, `scoring_date` | Customer, joining day, S, and the calendar date of S |
# MAGIC | `churn_next15` | **Label:** 1 if the customer places the churning request (the one behind their first FULL pickup) on days S..S+14 (15 days on every scoring day) |
# MAGIC | `label_final` | The window ended at least 30 days before the data date (so pending pickups have shown up), and no request to return everything from that window is still pending. Only these rows train and test the model |
# MAGIC
# MAGIC Which blocks the model uses is set by `CURRENT_BLOCKS` in the Settings cell of `churn_15d_model`; a block left out there
# MAGIC disappears from the model.
# MAGIC
# MAGIC ### Account actions (MoEngage app events, v14)
# MAGIC Each family gives two features: `<family>_events` = how many of its events happened on days 0..S-1 (and were exported before S), and
# MAGIC `<family>_days_since_last` = S minus the last day with one of them (999 = never).
# MAGIC | Family | Events counted | Why it matters |
# MAGIC |---|---|---|
# MAGIC | `renewal_commit` | Renewal Tenure Selected, Products Selected for Renewal, Renewal Summary Page Opened | looking at renewing: lowers risk, even for customers who also visited the return pages |
# MAGIC | `bundle_break` | bundle_break_sheet_shown, bundle_break_confirmed, bundle_break_abandoned | splitting a bundle usually means a partial return, not a full exit within 15 days |
# MAGIC | `buyout_pricing` | TTO Product Selection Loaded, TTO Product Selected, TTO Offers and Discounts Page Opened / Applied, TTO Proceed to Checkout | pricing a buy-out (keeping the item) rather than returning everything |
# MAGIC | `autopay_off` | ACM End Mandate status screen loaded, Autopay Renewals KM bottom sheet - Switch to manual payments | switching autopay off: raises risk |
# MAGIC