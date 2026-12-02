"""Build churn_15d_oot_test from the live churn_15d_model export (live50/): same data, feature and helper cells; cohort July-October;
train on July + August joiners, test on September + October joiners. No results / MLflow / input-table / chart cells of the model notebook."""
import json, copy, os
SRC, OUT = "live50/churn_15d_model.ipynb", "out13"; os.makedirs(OUT, exist_ok=True)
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
**Question:** a model trained on **July + August** joiners, does it keep its precision, recall, PR-AUC and lift on
**September and October** joiners, who played no part in building it?

**Built from `churn_15d_model` v13 on 03-Dec-2026** (same data, eligibility, label and feature code, copied). This is a
snapshot: if the model's features or settings change, regenerate this notebook. It never logs to MLflow and does not change
the main notebooks.

**How to use:** Run all. Only the Settings cell is meant to be edited (training and test months).

**How to read it:**
* A row counts only once its answer is final (30 days after its 15-day window). Today the test months have final rows
  mainly on the **early scoring days (14-42)**, where churn is lowest, so precision is naturally lower there. The coverage table
  shows which days exist; re-run as data grows (most September days by late December, October by January).
* So every comparison is **per scoring day** against the same days of the training months (4-fold, as `churn_15d_model`
  reports), or pooled with the training rows reweighted to the test's mix of days. **Lift** = precision / that day's churn rate.
* Every test number has a **90% interval** (bootstrap over test customers). "Holds" = the in-time value lies inside it.
* The model is trained on every final July + August row, so some of its labels were learned after early September scoring
  dates, just as the live model works. The strict frozen-snapshot version is the out-of-time cell in `churn_15d_checks`.
"""
settings = one("#  1. SETTINGS")
edit(settings, 'VERSION = "v13"\nCHANGE = "Trained on July + August 2026 joiners (was August only); same features and scoring days"',
     'VERSION = "oot-test (code of v13)"\nCHANGE = "Out-of-time test: train July + August joiners, test September + October joiners"')
edit(settings, 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-08-31"          # July + August joiners since v13 (MoEngage data from 27-Jun-2026)',
     'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-10-31"          # every month used below (the feature table is built once for all)\n'
     'TRAIN_MONTHS = ["2026-07", "2026-08"]                # joining months the model is trained on\n'
     'TEST_MONTHS = ["2026-09", "2026-10"]                 # later joining months it is tested on (never used for training)\n'
     'N_BOOT = 200                                         # bootstrap resamples for the 90% intervals')
edit(settings, 'LOG_RUN = globals().get("LOG_RUN", True)      # churn_15d_checks sets this to False, so its runs are not logged',
     'LOG_RUN = False                                # this notebook never logs to MLflow')
OOT_MD = """
## 4. Out-of-time test
Coverage (final rows per joining month and scoring day), then the per-day comparison, the pooled comparison on the test's mix of
days, benchmarks, calibration and call-list sizes. Read **lift, ROC-AUC and PR-AUC per scoring day** first; pooled precision on
mostly early days is low by construction.
"""
OOT = r'''
# =============================================================================
#  4. OUT-OF-TIME TEST: train on TRAIN_MONTHS joiners, test on TEST_MONTHS joiners (final rows only)
#    model     : the current features (CURRENT_BLOCKS) and settings (MODELS), exactly as churn_15d_model
#    in-time   : 4-fold out-of-fold scores on the training months (what churn_15d_model reports), per scoring day
#    out-of-time: trained on ALL final training rows, scored on the test months' final rows
#    best model: chosen on the training months only (in-time PR-AUC), never on the test
#    90% interval: N_BOOT bootstrap resamples of test customers; "holds" = the in-time value is inside the interval
# =============================================================================
rng_ = np.random.default_rng(SEED)
fin = FEATURE_TABLE[FEATURE_TABLE["label_final"]].reset_index(drop=True)
month = fin["acquired"].dt.strftime("%Y-%m").to_numpy()
tr, te = np.isin(month, TRAIN_MONTHS), np.isin(month, TEST_MONTHS)
COLS_OOT = FEATURES + DEPTH_FEATURES + [c_ for b in CURRENT_BLOCKS for c_ in OPTIONAL_FEATURES[b]]
X_oot = prep(fin, COLS_OOT); y_oot = fin["churn_next15"].to_numpy(); sd_oot = fin["scoring_day"].to_numpy(); uid_oot = fin["user_id"].to_numpy()

COVERAGE = (fin.assign(month=month).groupby(["month", "scoring_day"])["churn_next15"].agg(rows="size", churners="sum")
            .unstack("scoring_day").fillna(0).astype(int))
print(f"data to {DATA_END:%d-%b-%Y}. Final rows per joining month (rows / churners) and scoring day:")
print(COVERAGE["rows"].astype(str).add(" / ").add(COVERAGE["churners"].astype(str)).to_string())
assert tr.any() and te.any(), "no final rows in the training or test months yet"

fold_oot = uid_oot % 4
OOF_IN = {m_name: np.full(len(y_oot), np.nan) for m_name in MODELS}
for m_name, make in MODELS.items():
    for f_ in range(4):
        a_, b_ = tr & (fold_oot != f_), tr & (fold_oot == f_)
        OOF_IN[m_name][b_] = make().fit(X_oot[a_], y_oot[a_]).predict_proba(X_oot[b_])[:, 1]
BEST_OOT = max(MODELS, key=lambda m_: average_precision_score(y_oot[tr], OOF_IN[m_][tr]))
P_TEST = {m_name: make().fit(X_oot[tr], y_oot[tr]).predict_proba(X_oot[te])[:, 1] for m_name, make in MODELS.items()}
print(f"\ntraining rows {tr.sum():,} ({int(y_oot[tr].sum()):,} churners); test rows {te.sum():,} ({int(y_oot[te].sum()):,} churners); "
      f"best model (chosen on the training months) = {BEST_OOT}")


def day_metrics(p, yy):
    """PR-AUC, ROC-AUC and the riskiest-10% precision / recall / lift for one set of scores."""
    if yy.sum() == 0 or yy.sum() == len(yy):
        return {"PR-AUC": np.nan, "ROC-AUC": np.nan, "top 10% precision %": np.nan, "top 10% recall %": np.nan, "top 10% lift": np.nan}
    prec, rec, lift, _ = top_k(p, yy, 0.10)
    return {"PR-AUC": average_precision_score(yy, p), "ROC-AUC": roc_auc_score(yy, p), "top 10% precision %": 100 * prec,
            "top 10% recall %": 100 * rec, "top 10% lift": lift}


def boot_interval(p, yy, users, fn, n=N_BOOT):
    """5th-95th percentile of fn over bootstrap resamples of customers."""
    cust = np.unique(users); pos = {u_: np.where(users == u_)[0] for u_ in cust}
    vals = []
    for _ in range(n):
        idx = np.concatenate([pos[u_] for u_ in rng_.choice(cust, len(cust), replace=True)])
        vals.append(fn(p[idx], yy[idx]))
    return pd.DataFrame(vals).quantile([0.05, 0.95])


rows_ = []
for m_name in MODELS:
    pt = np.full(len(y_oot), np.nan); pt[te] = P_TEST[m_name]
    for s_ in sorted(set(sd_oot[te])):
        mi, mt = tr & (sd_oot == s_), te & (sd_oot == s_)
        if y_oot[mt].sum() < 5:
            continue                                            # fewer than 5 churners: too few to judge
        it, ot = day_metrics(OOF_IN[m_name][mi], y_oot[mi]), day_metrics(pt[mt], y_oot[mt])
        ci = boot_interval(pt[mt], y_oot[mt], uid_oot[mt], day_metrics)
        for k_ in ["PR-AUC", "ROC-AUC", "top 10% lift", "top 10% precision %"]:
            rows_.append({"model": m_name, "scoring day": int(s_), "metric": k_, "test rows": int(mt.sum()), "test churners": int(y_oot[mt].sum()),
                          "churn % in-time": round(100 * y_oot[mi].mean(), 2), "churn % test": round(100 * y_oot[mt].mean(), 2),
                          "in-time (Jul+Aug)": round(it[k_], 3), "test": round(ot[k_], 3),
                          "test 90% interval": f"{ci[k_].iloc[0]:.3f} - {ci[k_].iloc[1]:.3f}",
                          "holds": "yes" if ci[k_].iloc[0] <= it[k_] <= ci[k_].iloc[1] else ("test HIGHER" if it[k_] < ci[k_].iloc[0] else "test LOWER")})
OOT_DAYS = pd.DataFrame(rows_)
print(f"\nPER SCORING DAY, best model ({BEST_OOT}): in-time vs out-of-time (scoring days with at least 5 test churners)")
display(OOT_DAYS[OOT_DAYS["model"] == BEST_OOT].drop(columns="model"))
for m_name in MODELS:
    d_ = OOT_DAYS[OOT_DAYS["model"] == m_name]
    print(f"{m_name}: holds on {int((d_['holds'] == 'yes').sum())} of {len(d_)} day x metric checks; "
          f"test lower on {int((d_['holds'] == 'test LOWER').sum())}, test higher on {int((d_['holds'] == 'test HIGHER').sum())}")

# ---- pooled on the test's mix of days: in-time rows resampled to the same share of each scoring day ----
test_days = sorted(set(sd_oot[te])); share = pd.Series(sd_oot[te]).value_counts(normalize=True)
pool_idx = np.concatenate([rng_.choice(np.where(tr & (sd_oot == s_))[0], int(round(share[s_] * tr.sum())), replace=True)
                           for s_ in test_days if (tr & (sd_oot == s_)).any()])
rows_ = []
for m_name in MODELS:
    for label_, p_, yy, dd, uu in [("in-time, same day mix", OOF_IN[m_name][pool_idx], y_oot[pool_idx], sd_oot[pool_idx], uid_oot[pool_idx]),
                                    ("OUT-OF-TIME (test months)", P_TEST[m_name], y_oot[te], sd_oot[te], uid_oot[te])]:
        s_all = scores(p_, yy, dd)
        rows_.append({"model": m_name, "rows": label_, "churn %": round(100 * yy.mean(), 2), "PR-AUC": round(s_all["PR-AUC"], 3),
                      "within-day PR-AUC": round(s_all["within-day PR-AUC"], 3), "ROC-AUC": round(s_all["ROC-AUC"], 3),
                      "top 10% precision %": round(s_all["top 10% precision %"], 1), "top 10% recall %": round(s_all["top 10% recall %"], 1),
                      "top 10% lift": round(s_all["top 10% precision %"] / 100 / yy.mean(), 1)})
    ci = boot_interval(P_TEST[m_name], y_oot[te], uid_oot[te], lambda p_, yy: {"PR-AUC": average_precision_score(yy, p_), "ROC-AUC": roc_auc_score(yy, p_)})
    rows_[-1]["PR-AUC"] = f"{rows_[-1]['PR-AUC']} ({ci['PR-AUC'].iloc[0]:.3f}-{ci['PR-AUC'].iloc[1]:.3f})"
    rows_[-1]["ROC-AUC"] = f"{rows_[-1]['ROC-AUC']} ({ci['ROC-AUC'].iloc[0]:.3f}-{ci['ROC-AUC'].iloc[1]:.3f})"
# benchmarks on the test rows (no model)
rule_ = (fin["return_deepest_step"] * 1000 - fin["return_days_since_deepest"].clip(upper=999)).to_numpy(float)[te]
for label_, p_ in [("benchmark: random", rng_.random(te.sum())), ("benchmark: simple rule", rule_)]:
    s_all = scores(p_, y_oot[te], sd_oot[te])
    rows_.append({"model": "no model", "rows": label_, "churn %": round(100 * y_oot[te].mean(), 2), "PR-AUC": round(s_all["PR-AUC"], 3),
                  "within-day PR-AUC": round(s_all["within-day PR-AUC"], 3), "ROC-AUC": round(s_all["ROC-AUC"], 3),
                  "top 10% precision %": round(s_all["top 10% precision %"], 1), "top 10% recall %": round(s_all["top 10% recall %"], 1),
                  "top 10% lift": round(s_all["top 10% precision %"] / 100 / y_oot[te].mean(), 1)})
OOT_POOLED = pd.DataFrame(rows_)
print("\nPOOLED over the test's scoring days (in-time rows resampled to the same mix of days; 90% interval in brackets)")
display(OOT_POOLED)

# ---- calibration: predicted vs actual churn per scoring day (best model) ----
cal = pd.DataFrame({"day": sd_oot[te], "predicted %": 100 * P_TEST[BEST_OOT], "actual %": 100 * y_oot[te]}).groupby("day").mean().round(2)
cal["in-time predicted %"] = pd.Series(100 * OOF_IN[BEST_OOT][tr]).groupby(sd_oot[tr]).mean().round(2)
cal["in-time actual %"] = pd.Series(100 * y_oot[tr]).groupby(sd_oot[tr]).mean().round(2)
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
CHART = r'''
# =============================================================================
#  CHART: in-time vs out-of-time per scoring day (best model), with the test's 90% interval
# =============================================================================
import matplotlib.pyplot as plt
d_ = OOT_DAYS[OOT_DAYS["model"] == BEST_OOT]
fig, axes = plt.subplots(1, 3, figsize=(17, 4), facecolor="#fcfcfb")
for ax, k_ in zip(axes, ["PR-AUC", "ROC-AUC", "top 10% lift"]):
    m_ = d_[d_["metric"] == k_]
    lo = m_["test 90% interval"].str.split(" - ").str[0].astype(float); hi = m_["test 90% interval"].str.split(" - ").str[1].astype(float)
    ax.plot(m_["scoring day"], m_["in-time (Jul+Aug)"], marker="o", color="#86b6ef", label="in-time (July + August, 4-fold)")
    ax.errorbar(m_["scoring day"], m_["test"], yerr=[m_["test"] - lo, hi - m_["test"]], marker="o", color="#eb6834", capsize=3,
                label="out-of-time (test months), 90% interval")
    ax.set_title(k_, loc="left", fontsize=10); ax.set_xlabel("scoring day"); ax.set_facecolor("#fcfcfb")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
axes[0].legend(fontsize=8)
fig.suptitle(f"Does the model hold on later joiners? {BEST_OOT}, trained on {', '.join(TRAIN_MONTHS)}, tested on {', '.join(TEST_MONTHS)}",
             x=0.01, ha="left")
fig.tight_layout(); plt.show()
'''
keep = [one(k) for k in ["#  SETUP: joiners between", "#  APP EVENTS", "#  OPTIONAL BLOCK: SERVICE REQUESTS", "#  OPTIONAL BLOCK: DAYS SINCE JOINING",
                         "#  OPTIONAL BLOCKS: CHECKOUT FACTS", "#  OPTIONAL BLOCK: APP BEHAVIOUR", "#  ELIGIBILITY AS OF THE SCORING DAY",
                         "#  FEATURE TABLE: one row per customer", "#  MODEL HELPERS"]]
cells = [md(README), settings, one("## 2. Data and features")] + keep + [one("## 3. Sanity checks"), one("#  3. SANITY CHECKS"),
         md(OOT_MD), code(OOT), code(CHART)]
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
