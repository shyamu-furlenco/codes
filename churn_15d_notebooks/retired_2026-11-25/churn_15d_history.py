# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_history: change log, scores of every change, feature dictionary
# MAGIC * **Change log** (below): every version, what changed, why, and its effect.
# MAGIC * **Scores of every run** (code cell, interactive tables): read from MLflow and the run log written by `churn_15d_model` (all metrics, 4-fold and held-out),
# MAGIC   plus the runs before the split (v5 .. v10, from the legacy log).
# MAGIC * **Feature dictionary** (end): what every model column means and how it is calculated.

# COMMAND ----------

# MAGIC %run ./churn_15d_config

# COMMAND ----------

# =============================================================================
#  SCORES OF EVERY RUN (nothing is recomputed). Tables are interactive: sort or filter a column, or click "+" to chart
#    1. MLflow: one row per run of churn_15d_model, the current model (best type), every metric, 4-fold
#    2. run log: the current model per version and model type, with the change vs the previous version
#    3. like for like inside each run: current minus its reference (same data)
#    4. runs before the split (legacy log): best model per change
#    chart: the current model across versions
# =============================================================================
import os
import matplotlib.pyplot as plt
TRACK = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 5% accuracy %",
         "top 10% precision %", "top 10% recall %", "top 10% accuracy %"]
try:
    import mlflow
    runs = mlflow.search_runs(experiment_names=[MLFLOW_EXPERIMENT], order_by=["attributes.start_time ASC"])
except Exception as err:
    runs = pd.DataFrame(); print(f"MLflow not readable ({type(err).__name__}: {err})")
if len(runs):
    cols = ["tags.version", "tags.change", "params.data_end", "params.best_model"] + sorted(c_ for c_ in runs.columns if c_.startswith("metrics."))
    MLFLOW_RUNS = runs[[c_ for c_ in cols if c_ in runs]].rename(columns=lambda c_: c_.split(".", 1)[1])
    print(f"1. Every run in MLflow ({len(MLFLOW_RUNS)} runs): the 11 headline numbers of the current model (best type, 4-fold)")
    display(MLFLOW_RUNS)
if os.path.exists(RUN_LOG):
    log = pd.read_csv(RUN_LOG, dtype={"data_end": str}).sort_values("run_at")
    cur = log[log["role"] == "current"].drop_duplicates(["cohort", "version", "data_end", "model"], keep="last")
    BY_VERSION = cur[["run_at", "version", "change", "cohort", "data_end", "model", "rows", "churners"] + [f"4-fold {m_}" for m_ in TRACK]].copy()
    for m_ in TRACK:
        BY_VERSION[f"change in {m_}"] = BY_VERSION.groupby(["cohort", "model"])[f"4-fold {m_}"].diff()
    print("2. Current model per version (4-fold; 'change in' = vs the previous version, same cohort and model type)")
    display(BY_VERSION.round(4))
    ref = log[log["role"] == "reference"].set_index(["cohort", "version", "data_end", "model"])
    LIKE_FOR_LIKE = (cur.set_index(["cohort", "version", "data_end", "model"])[[f"4-fold {m_}" for m_ in TRACK]]
                     - ref[[f"4-fold {m_}" for m_ in TRACK]]).dropna(how="all").reset_index()
    print("3. Like for like inside each run: current minus its reference (same data)")
    display(LIKE_FOR_LIKE.round(4))
    best = cur[cur["best"].astype(bool)]
    fig, axes = plt.subplots(1, 5, figsize=(17, 3.4), facecolor="#fcfcfb")
    for ax, m_ in zip(axes, ["PR-AUC", "ROC-AUC", "top 10% precision %", "top 10% recall %", "top 10% accuracy %"]):
        ax.plot(best["version"], best[f"4-fold {m_}"], marker="o", color="#eb6834")
        for xv, yv in zip(best["version"], best[f"4-fold {m_}"]):
            ax.annotate(f"{yv:.3f}" if "%" not in m_ else f"{yv:.1f}", (xv, yv), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=8)
        ax.set_title(m_, loc="left", fontsize=10); ax.set_facecolor("#fcfcfb"); [ax.spines[s_].set_visible(False) for s_ in ["top", "right"]]
    fig.suptitle("Current model across versions (best model type, 4-fold)", x=0.01, ha="left"); fig.tight_layout(); plt.show()
else:
    print(f"no runs in {RUN_LOG} yet: run churn_15d_model once")
if os.path.exists(LEGACY_RUN_LOG):
    leg = pd.read_csv(LEGACY_RUN_LOG, dtype={"data_end": str})
    keep = [c_ for c_ in ["run_at", "change", "data_end", "optional blocks", "features", "model", "PR-AUC", "4-fold PR-AUC",
                          "4-fold within-day PR-AUC", "4-fold ROC-AUC", "4-fold top 5% precision %", "4-fold top 5% recall %",
                          "4-fold top 5% accuracy %", "4-fold top 10% precision %", "4-fold top 10% recall %", "4-fold top 10% accuracy %"] if c_ in leg]
    LEGACY = leg[leg["best in run"].astype(bool)].sort_values("run_at").drop_duplicates(["change", "data_end"], keep="last")[keep]
    print("4. Runs before the split (legacy log, best model per change; empty = metric not tracked then)")
    display(LEGACY.round(4))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Change log: what changed and what it did to the metrics
# MAGIC Newest last. **Best model** = the highest held-out PR-AUC in that run. **Within-day PR-AUC** (from v7) = PR-AUC inside each scoring day, averaged: the calendar cannot raise it, so it shows real gains. Random = the base rate (about 2.6%).
# MAGIC Numbers within one row come from the same run. Rows from different days are on slightly different data (the data
# MAGIC date moves), so read small differences (about ±0.005 PR-AUC) as noise. The run-log cell under the model cell adds every
# MAGIC new run automatically.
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
# MAGIC
# MAGIC Every step raised every metric except one: v5's top-10% numbers dipped slightly (precision 11.32% → 11.29%, within noise), because return depth helps the top 5% only.
# MAGIC
# MAGIC **Tested, not added (local test on warehouse data, 19-Nov):** the scoring day as a feature lifts 4-fold PR-AUC to 0.135
# MAGIC (baseline) / 0.139 (with depth) and top 5% precision to about 19%. Not added: it is not app behaviour (see v1 → v2).
# MAGIC
# MAGIC **Data facts behind the ceiling (19-Nov, data to 18-Nov):** of 2,178 churners, 709 (32.6%) fired no return event before
# MAGIC the day of their request (638 only in the request session itself, 71 none at all), so no return-flow feature can rank
# MAGIC them early. See the churner cell under the app-events cell.

# COMMAND ----------

# MAGIC %md
# MAGIC # Churn feature table and baseline model: August-2026 joiners
# MAGIC
# MAGIC **Question:** from what a customer has done so far (app use, service requests, orders), will they place the request to leave in the **next 15 days**?
# MAGIC
# MAGIC **Every model feature is explained in the Feature dictionary below the change log.**
# MAGIC
# MAGIC ### How the table is built
# MAGIC * **Customers:** first rental item delivered or activated in August 2026, with a MoEngage id.
# MAGIC * **Scoring days:** every customer is checked on day **15, 30, 45, 60 and 75** after joining, giving one row per check, as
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
# MAGIC ### Optional feature blocks (added 19-Nov-2026)
# MAGIC Extra feature groups live in their own cell, each with an on/off switch (for example `USE_SERVICE_REQUESTS`). A block
# MAGIC adds its columns to the feature table and a "+ return depth + <block>" model to the comparison. To drop a block, turn its
# MAGIC switch off or delete its cell and run from the top: nothing else changes. The setup cell starts `OPTIONAL_BLOCKS` empty.
# MAGIC
# MAGIC **Caveats:** only about 2,000 churners, so the test numbers are noisy. The churn rate per row is low (about 1-5%), so
# MAGIC judge the model by **lift** (times better than random), not raw precision. The cohort is August only, so the model hasn't
# MAGIC been tested on later months.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Feature dictionary: every column the model uses (29 features, v8)
# MAGIC One row per customer per **scoring day S** (15, 30, 45, 60, 75 days after joining). Every feature is measured **as of S**:
# MAGIC only what happened **before day S** counts, so the model never sees the future.
# MAGIC
# MAGIC **Rules that apply to every feature**
# MAGIC * **Customer:** first FURLENCO_RENTAL item (not cancelled) delivered or activated in August 2026, with a MoEngage id.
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
# MAGIC | `days_since_joining` | How far into their rental the customer is | The scoring day S itself. Lock-ins end about day 91 for 99.6% of joiners, so risk peaks near day 75-90 | 75 |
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
# MAGIC Each optional block (service requests, days since joining, checkout facts, upsell orders) can be switched off in its own
# MAGIC cell. Its features then disappear from the model.