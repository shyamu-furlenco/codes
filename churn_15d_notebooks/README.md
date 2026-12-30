# churn_15d notebooks: backup

The 15-day churn model lives in Databricks, folder `churn modeling/churn_15d`. Since 25-Nov-2026 it is **three notebooks**
plus one MLflow experiment:

| Notebook | Use |
|---|---|
| `churn_15d_model` | run this: settings, data and features, 13 sanity checks, results; logs each run to MLflow |
| `churn_15d_checks` | optional: deep checks and one-off analysis (runs the model notebook without logging) |
| `churn_15d_history` | read: scores of every run (from MLflow), change log, feature dictionary |
| `churn_15d_experiment` | MLflow: 11 numbers per run, plus files with the detail |

## What is in this folder
* `current/`: the three notebooks as uploaded on 25-Nov-2026 (source only, no outputs). Databricks is the live copy;
  this is a snapshot for comparing versions.
* `retired_2026-11-25/`: the six notebooks they replaced (config, features, model, validation, history, analysis) and the
  CSV run log, source only. Nothing in them is lost: their code is in the three notebooks above (same features, same
  scores), and the run log's content is also attached to the v10 run in MLflow.

## Restoring a notebook
Databricks: Workspace, right-click a folder, Import, choose the `.py` file. It opens as a notebook.
