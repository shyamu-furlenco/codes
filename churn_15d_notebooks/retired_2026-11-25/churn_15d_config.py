# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_config: everything you change between runs
# MAGIC Used by `churn_15d_model`, `churn_15d_validation` and `churn_15d_analysis` (each starts with `%run ./churn_15d_config`).
# MAGIC **To make a change:** edit `VERSION` and `CHANGE`, set `CURRENT_BLOCKS`, and point `REFERENCE_*` at the version you compare
# MAGIC against. Then run `churn_15d_model`; it logs every metric. Record the "what and why" in `churn_15d_history`.

# COMMAND ----------

# =============================================================================
#  CONFIG (shared by the 15-day churn notebooks)
# =============================================================================
VERSION = "v10"
CHANGE = "Notebook split into config / features / model / validation / history / analysis (no model change)"

# cohort: customers whose first rental item was delivered or activated in these dates
ACQ_FROM, ACQ_TO = "2026-08-01", "2026-08-31"

# blocks the CURRENT model uses (every block is always built; leave one out here to drop it from the model)
ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]
CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour"]
# the version the current model is compared with (the no-harm check: current must be equal or better on every metric)
REFERENCE_NAME = "v7.1"
REFERENCE_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders"]

# label rules
WINDOW = 15                     # churn request on days S .. S+14 after the scoring day S
LABEL_BUFFER_DAYS = 30          # a label counts only 30 days after its window (pickups show up late)

# output
VERBOSE = False                 # True: the features notebook also prints its analysis tables
DATA_FOLDER = "/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d"
RUN_LOG = f"{DATA_FOLDER}/churn_15d_run_log.csv"                  # one row per model and feature set per run (all metrics)
MLFLOW_EXPERIMENT = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/churn_15d_experiment"   # every run, readable in Databricks
LEGACY_RUN_LOG = ("/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/MoEngage churn presentation/"
                  "churn_feature_table_aug_run_log.csv")            # runs before the split (v5 .. v10)
assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES) and set(REFERENCE_BLOCKS) <= set(ALL_BLOCK_NAMES), "unknown block name"
print(f"config: {VERSION} | cohort {ACQ_FROM}..{ACQ_TO} | current blocks: {', '.join(CURRENT_BLOCKS) or 'none'} | "
      f"compared with {REFERENCE_NAME} | window {WINDOW} days | label wait {LABEL_BUFFER_DAYS} days")