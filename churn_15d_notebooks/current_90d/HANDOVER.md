# churn_90d: code handover (22 Dec 2026)

The business handover (status, results, decisions, open items, asset links) is the Google Doc
"Churn model handover: 90-day churn prediction"
(https://docs.google.com/document/d/1Cl5ri0drTpxalhMnW1XvudR5E7L5vJ7AzxP1gDO5rfM/edit; a copy of its first version is in
`handover/churn_model_handover.html`). This file is the code guide only.

## What the model does
For each new customer, at days 15, 30, 45, 60 and 75 after joining, it scores the risk that they ask to return
everything (a FULL return request) by day 90. The call list = the riskiest 10% of customers still active at that
check-in, skipping anyone already called. Model: gradient boosting (scikit-learn HistGradientBoostingClassifier),
61 features, trained on July 2026 joiners only. Version name: **v1-90d**, frozen on 21 Dec 2026.

## Where the live copy is
Databricks, folder `churn modeling/churn_90d` (currently under the original owner's user folder; it must be moved to a
shared folder, see the Google Doc). The `.ipynb` files here are snapshots of those notebooks.

| Notebook | Use |
|---|---|
| `churn_90d_model` | run this: settings cell, data and features, checks, results, EARLY CATCH cell (who was caught and how many days before asking); logs to `churn_90d_experiment` |
| `churn_90d_oot_test` | out-of-time test: train on July, test on August and September 1-12; logs to `churn_90d_oot_experiment` |
| `churn_90d_checks` | optional deep checks (runs the model notebook without logging) |
| `churn_90d_history` | read: every run's scores from MLflow, change log, feature dictionary |

Key settings (settings cell of `churn_90d_model`): `CHURN_DAYS = 90`, `LABEL_TO_HORIZON = True` (label = request between
the check-in day and day 90), checkpoints 15/30/45/60/75, `LABEL_BUFFER_DAYS = 6` (decided: enough), training cohort July
2026, `CURRENT_BLOCKS` = feature groups in use (cart-and-checkout and order-system events were tested and are NOT in use).

## Frozen model
* `frozen/gb_july_v1-90d.joblib`: the model. `frozen/MANIFEST.json`: the 61 features in input order, sha256 of the
  model and data files, reference results, and the pre-registered October test. `frozen/freeze.py` made both.
* Same three files are attached to the MLflow run "FROZEN v1-90d (21 Dec 2026) - model for October test and trial" in
  `churn_90d_experiment`.
* Inputs go through the notebook's `prep` (MODEL HELPERS cell): days-since features capped at 120, then log1p.
* Do not retrain before the October test is read (October joiners are final around mid-February 2027).

## Local scripts in this folder
All run from a working folder laid out like the original laptop folder `churn_90d_workspace/` (data is NOT in git:
customer-level, 842 MB; see "Data" below).

| Path | What it does |
|---|---|
| `sql_ja5/*.sql` | read-only warehouse pulls for July-November joiners (cohort, orders, concerns, MoEngage export, return item states, item exits, categories, SMS events, cart events, cancels). Output CSVs go to `ja5/` |
| `helpers/qk.py`, `helpers/sqlq2.py` | run one `.sql` file and save a CSV. Token from env `DATABRICKS_TOKEN` (never hard-code it) |
| `harness90.py`, `harness90c.py` | run `churn_90d_model` locally on the pulls (Spark reads swapped for the CSVs), check the feature table against a reference, and save the state to `dyn_v90all.pkl` (feature table, settings, data end) |
| `harness_oot90*.py`, `build90.py` | same for the out-of-time notebook; `build90.py` builds the notebooks |
| `monthly_test/oot_months.py` | first month-by-month test (18 Dec) |
| `call_list_and_month_test/calllist.py <share>` | July out-of-fold + August/September: the three calling rules (A call every check-in, B skip and refill, C skip already called). Outputs `calllist_*_<share>.csv` |
| `call_list_and_month_test/build_months90.py` | one row per joiner July-November (no user_id): risk rank at each check-in, request day. Writes `imp/churn_months90.json` (the playground's "Later months" data) |
| `call_list_and_month_test/months_eval.py` | per month: calls, customers called, caught, precision, recall, flagged 30+/45+ days before asking, PR-AUC. Writes `months_eval_10.csv` |
| `call_list_and_month_test/months_grid.py` | per month and rule: precision and recall at call shares 1/2/5/10/20% by days flagged before asking (0/15/30/45/60+). Writes `months_grid.csv` |
| `call_list_and_month_test/log_months_mlflow.py` | logs one MLflow run per month to `churn_90d_month_test_experiment` (set `MONTH_TEST_EXPERIMENT` after the folder moves) |
| `playground/` | sources of the "Churn Model Playground" page; `index_live_v14.html` = the live page on 22 Dec |
| `rollout/index.html` | the "Churn model rollout plan" explainer page |

Reference numbers (riskiest 10%, skip already called; `months_eval_10.csv`): July out-of-fold 37.3% precision / 49.4%
recall / PR-AUC 0.323; August 37.3% / 49.0% / 0.331; September 1-12 37.5% / 50.3% / 0.343. Re-running the scripts on the
same data must reproduce these exactly (ties are broken with a fixed random seed).

## Data
* Inputs used: `ja5/` (July-November pulls), `ja2/join_categories.csv`, `ja2/profile_users.csv`, `ja3/cohort2.csv`,
  `ja3/ev_export.csv`, and `dyn_v90all.pkl`.
* The pulls (`ja5/`), feature table (`dyn_v90all.pkl`), event exports and other inputs are customer-level and stay out of
  git. They can be rebuilt from `sql_ja5/` with `helpers/qk.py`, except that live tables change over time, so a re-pull
  will not match 17 Dec exactly. Keep the 17 Dec copy in company storage (for example a Databricks Volume).
* Customer data must never go to personal storage or outside Databricks/company systems.

## Data traps found during this work
* `return_items.fulfillment_date` / `cancelled_at` are unreliable: use `state_transitions` for RETURN_ITEM.
* `completed_tenures` rows are monthly renewal rows and unreliable; since Sep 2026 bundles renew item by item.
* `items.payment_details` and delivery address are overwritten after the order: take checkout facts from `orders`.
* `items.tenure_*` and renewals describe the current renewal cycle, not checkout: using them leaks the outcome.
* MoEngage data (`furlenco_silver.moengage`) starts 27 Jun 2026; `event_attributes` are empty.
* Chatbot data joins on `auth_id`, not `user_id`, and starts 19 Aug 2026.
* Request-to-pickup lag: median 6 days, 95th percentile 14 days.
* 51% of product concerns are auto-cancelled drafts.
