"""Run the 3 consolidated notebooks locally (out3/): Spark reads replaced by the warehouse pulls, MLflow in a local file store.
Compares the model notebook's feature table and scores with the v10 reference (h_ref.py), then runs the checks and history."""
import json, os, shutil, sys, time, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt; plt.show = lambda: plt.close("all")
DATA, ACQ, GRID, TAG = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
shutil.rmtree(f"mlruns_h4_{TAG}", ignore_errors=True); os.environ["MLFLOW_TRACKING_URI"] = f"file:./mlruns_h4_{TAG}"
import mlflow
BLOCK_HOOK = {}
exec(open('block_hooks.py').read()) if os.path.exists('block_hooks.py') else None
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
NB = {n: ["".join(c["source"]) for c in json.load(open(os.environ.get("NBDIR","out45")+f"/churn_90d_{n}.ipynb"))["cells"] if c["cell_type"] == "code"]
      for n in ["model"]}
find = lambda nb, key: next(s for s in NB[nb] if key in s)


def display(obj, *a, **k):
    print(obj.to_string() if hasattr(obj, "to_string") else obj)


def split_spark(code, start, end="# ---- pandas from here"):
    head, rest = code.split(start, 1)
    return head, end + rest.split(end, 1)[1]


t0 = time.time()
# ---- 1. Settings, then seed the local MLflow store with a 'previous run' (to exercise sanity check 13) ----
exec(find("model", "#  1. SETTINGS").replace("SCORING_DAYS = [15, 30, 45, 60, 75]", f"SCORING_DAYS = {GRID}").replace('ACQ_FROM, ACQ_TO = "2026-08-01", "2026-08-31"', f"ACQ_FROM, ACQ_TO = {ACQ}"))
exec(os.environ.get('OVR',''))
assert LOG_RUN is True
mlflow.set_experiment(MLFLOW_EXPERIMENT)
with mlflow.start_run(run_name="v10 | data to 23-Nov-2026"):
    mlflow.set_tags({"version": "v10", "change": "seeded copy of the live v10 run", "cohort": "2026-08"})
    mlflow.log_params({"data_end": "2026-11-23", "best_model": "logistic regression", "final_rows": 51918, "churners": 882})
    mlflow.log_metrics({"1_pr_auc": 0.1021, "2_roc_auc": 0.7173, "4_precision_top10": 6.99})

# ---- 2. data cells with Spark reads replaced ----
setup = find("model", "#  SETUP: joiners between ACQ_FROM")
exec(setup.split("refreshed = spark")[0].replace("from pyspark.sql import functions as F", "")
     .replace('spark.conf.set("spark.sql.session.timeZone", "UTC")', ""))
c = pd.read_csv(f"{DATA}/cohort2.csv", parse_dates=["acquired", "decision_day", "pickup_date", "data_end"]); DATA_END = c["data_end"].iloc[0]
c = c[c["acquired"].between(ACQ_FROM, ACQ_TO)].reset_index(drop=True)                      # the notebook reads only this cohort
k = c[["user_id", "acquired"]].copy(); k["has_moengage_id"] = c["has_moe"] == 1
k["request_day_n"] = (c["decision_day"] - k["acquired"]).dt.days
k["outcome"] = np.where(k["request_day_n"].between(0, CHURN_DAYS), OUTCOMES[0], OUTCOMES[1])
k["decision_day_n"] = k["request_day_n"].where(k["outcome"] == OUTCOMES[0])
k["pickup_day_n"] = (c["pickup_date"] - k["acquired"]).dt.days.where(k["outcome"] == OUTCOMES[0]); seen = k[k["has_moengage_id"]].copy()
EVX = pd.read_csv(f"{DATA}/ev_export.csv")
h, t = split_spark(find("model", "#  APP EVENTS"), "ev_daily = (spark")
exec(h); ev_daily = EVX[EVX["event"].isin(ALL_EVENTS)].copy(); exec(t)

x_ = pd.read_csv(f"{DATA}/concerns.csv"); x_ = x_[x_.vertical == "FURLENCO_RENTAL"]
sr_conc_l = x_.drop_duplicates("concern_id")[["concern_id", "user_id"]].assign(deleted_at=pd.NaT)
sr_states_l = (x_.dropna(subset=["to_state"]).drop_duplicates(["concern_id", "from_state", "to_state", "st_at"])
               [["concern_id", "from_state", "to_state", "st_at"]].rename(columns={"st_at": "at"}))
sr_states_l["at"] = pd.to_datetime(sr_states_l["at"], format="mixed")
h, t = split_spark(find("model", "#  OPTIONAL BLOCK: SERVICE REQUESTS"), "since = d(")
exec(h + "sr_conc, sr_states = sr_conc_l, sr_states_l\n" + t)
exec(find("model", "#  OPTIONAL BLOCK: DAYS SINCE JOINING"))
OL = pd.read_csv(f"{DATA}/orders.csv")[["order_id", "user_id", "created_at", "source", "payable_total", "discount_total", "volume_cft"]]
cx_ = pd.read_csv(f"{DATA}/cancels.csv")
OL = OL.merge(cx_[cx_.kind == "ORDER"][["order_id", "cancelled_at"]], on="order_id", how="left")
IL = cx_[cx_.kind == "ITEM"].rename(columns={"id": "item_id"})[["item_id", "order_id", "cancelled_at"]]
for df_ in (OL, IL):
    for col in [c_ for c_ in ["created_at", "cancelled_at"] if c_ in df_]:
        df_[col] = pd.to_datetime(df_[col], format="mixed")
h, t = split_spark(find("model", "#  OPTIONAL BLOCKS: CHECKOUT FACTS"), "since = d(")
exec(h + "orders, order_items = OL.copy(), IL.copy()\n" + t)
h, t = split_spark(find("model", "#  OPTIONAL BLOCK: APP BEHAVIOUR"), "app_daily = (spark")
exec(h + "app_daily = EVX[EVX['event'].isin(list(APP_FAMILY_OF))].copy()\n" + t)
E15 = pd.read_csv(f"{DATA}/events15_new.csv").merge(c[["user_id", "acquired"]], on="user_id")
E15["day"] = (E15["acquired"] + pd.to_timedelta(E15["day_n"], unit="D")).dt.strftime("%Y-%m-%d")
E15["export_day"] = (E15["acquired"] + pd.to_timedelta(E15["avail_n"], unit="D")).dt.strftime("%Y-%m-%d")
E15 = E15.rename(columns={"n": "events"})[["user_id", "event", "day", "export_day", "events"]]
h, t = split_spark(find("model", "#  OPTIONAL BLOCK: ACCOUNT ACTIONS"), "acc_daily = (spark")
exec(h + "acc_daily = E15[E15['event'].isin(list(ACC_FAMILY_OF))].copy()\n" + t)
if any("#  OPTIONAL BLOCK: PRODUCT MIX" in s_ for s_ in NB["model"]):
    h, t = split_spark(find("model", "#  OPTIONAL BLOCK: PRODUCT MIX"), "# ---- Spark reads")
    exec(h + "cat_rows = pd.read_csv(f'{DATA}/x_cat.csv' if os.path.exists(f'{DATA}/x_cat.csv') else 'imp/x_cat.csv')\n" + t)
    h, t = split_spark(find("model", "#  OPTIONAL BLOCK: ORDER-SYSTEM EVENTS"), "# ---- Spark reads")
    SMS_LOCAL = pd.read_csv(f"{DATA}/x_sms.csv" if os.path.exists(f"{DATA}/x_sms.csv") else "imp/x_sms.csv").merge(c[["user_id", "acquired"]], on="user_id")
    SMS_LOCAL["day"] = SMS_LOCAL["acquired"] + pd.to_timedelta(SMS_LOCAL["day_n"], unit="D")
    SMS_LOCAL = SMS_LOCAL[["user_id", "name", "day", "n"]]
    exec(h + "sms_daily = SMS_LOCAL.copy()\n" + t)
if any("#  OPTIONAL BLOCK: CART AND CHECKOUT" in s_ for s_ in NB["model"]):
    h, t = split_spark(find("model", "#  OPTIONAL BLOCK: CART AND CHECKOUT"), "# ---- Spark reads")
    CL = pd.read_csv(f"{DATA}/cart_events.csv").merge(c[["user_id", "acquired"]], on="user_id")
    CL["day"] = CL["acquired"] + pd.to_timedelta(CL["day_n"], unit="D"); CL["export_day"] = CL["acquired"] + pd.to_timedelta(CL["avail_n"], unit="D")
    CL = CL.rename(columns={"n": "events"})[["user_id", "event", "day", "export_day", "events"]]
    exec(h + "cart_daily = CL.copy()\n" + t)
h, t = split_spark(find("model", "#  ELIGIBILITY AS OF THE SCORING DAY"), "it_sdf = (spark")
E = pd.read_csv(f"{DATA}/elig.csv")
held_items = E[E.kind == "ITEM"][["item_id", "user_id", "started"]].astype({"user_id": "int64"})
item_exits = pd.read_csv(f"{DATA}/item_exits.csv")[["item_id", "to_state", "at"]]
item_exits["at"] = pd.to_datetime(item_exits["at"], format="mixed")
item_returns = pd.read_csv(f"{DATA}/ri_states.csv")
for col in ["placed_at", "cancelled_at", "completed_at"]:
    item_returns[col] = pd.to_datetime(item_returns[col], format="mixed")
exec(h + t)
for key_ in ["#  OPTIONAL BLOCK: RETURN ATTEMPTS", "#  OPTIONAL BLOCK: PAYMENT HEALTH", "#  OPTIONAL BLOCK: CHATBOT"]:
    if any(key_ in s_ for s_ in NB["model"]):
        exec(BLOCK_HOOK.get(key_, lambda c_: c_)(find("model", key_)))

# ---- 3. feature table, helpers, sanity checks, results, MLflow, chart ----
for key in ["#  FEATURE TABLE", "#  MODEL HELPERS", "#  3. SANITY CHECKS", "#  4. RESULTS", "#  MLFLOW: log this run", "#  SUMMARY CHART"]:
    print(f"\n######## model: {key}"); exec(find("model", key))
print(f"\n[model notebook done in {time.time() - t0:.0f}s]")


print("\n======== SUMMARY", TAG, "| grid", SCORING_DAYS, "| cohort", ACQ_FROM, ACQ_TO)
print("sanity:", SANITY["result"].value_counts().to_dict())
print(FOURFOLD.loc["current"].loc[BEST].round(3).to_string())
per_day.to_csv(f"p1_perday_{TAG}.csv"); ALERTS.to_csv(f"p1_alerts_{TAG}.csv", index=False); FOURFOLD.to_csv(f"p1_fourfold_{TAG}.csv")
if TAG == "aug15":
    ref_ = pd.read_csv("ref_fourfold.csv", index_col=[0, 1])
    assert np.allclose(FOURFOLD.to_numpy(), ref_.loc[FOURFOLD.index].to_numpy(), atol=1e-12)
    pd.testing.assert_frame_equal(FEATURE_TABLE.reset_index(drop=True), pd.read_pickle("ref_ft.pkl").reset_index(drop=True))
    print("REGRESSION: identical to v10")
cv_ = CV[CV.role.isin(["current", "reference"])].pivot_table(index=["model", "fold"], columns="role", values=["within-day PR-AUC", "PR-AUC"])
for m_ in MODELS:
    w_ = int((cv_.loc[m_, ("within-day PR-AUC", "current")] > cv_.loc[m_, ("within-day PR-AUC", "reference")]).sum())
    p_ = int((cv_.loc[m_, ("PR-AUC", "current")] > cv_.loc[m_, ("PR-AUC", "reference")]).sum())
    print(f"FOLDS {m_}: within-day better on {w_}/4, PR-AUC better on {p_}/4")
print("NO-HARM vs v11.1 (current minus reference):"); print(nh.round(4).to_string())
for b_ in [b for b in CURRENT_BLOCKS if b not in REFERENCE_BLOCKS]:
    cols_ = OPTIONAL_FEATURES[b_]
    print(f"[{b_}] rows with any non-zero value: " + ", ".join(f"{c_} {100 * (data[c_].where(~c_.endswith('since'), 0).ne(0) if False else (data[c_] != (NEVER if 'since' in c_ else 0))).mean():.2f}%" for c_ in cols_))
import pickle
pickle.dump({"FT": FEATURE_TABLE, "ev": ev, "steps": steps, "SUBMITS": SUBMITS, "NEVER": NEVER, "FEATURES": FEATURES,
             "DEPTH": DEPTH_FEATURES, "OPT": OPTIONAL_FEATURES, "CURRENT_BLOCKS": CURRENT_BLOCKS, "FOURFOLD": FOURFOLD, "BEST": BEST,
             "DATA_END": DATA_END}, open(f"dyn_{TAG}.pkl", "wb"))
print("saved", f"dyn_{TAG}.pkl")
