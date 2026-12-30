"""Parameter tuning for the 15-day model (v13 features, July + August joiners, data to 30-Nov), strict protocol.
Stage 1 (selection): 4-fold CV on JULY joiners only -> best gradient-boosting and best logistic-regression settings.
Stage 2 (confirmation, August never used in stage 1): test = August customers in fold f, train = everyone else not in fold f
          (2 splits x 4 folds = 8), current vs selected; plus out-of-time: train July, test August.
Pass (fixed before any result): PR-AUC and within-day better on >= 6 of 8 folds, mean gain > 0.0010 (2 x noise), no metric
          mean worse by more than the noise, and out-of-time within-day better."""
import json, pickle, time, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); pd.set_option("display.width", 250)
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
P = pickle.load(open("dyn_r_ja.pkl", "rb"))
exec(next("".join(c["source"]) for c in json.load(open("out12/churn_15d_model.ipynb"))["cells"] if "#  MODEL HELPERS" in "".join(c["source"])))
FT = P["FT"]; D = FT[FT["label_final"]].reset_index(drop=True)
COLS = P["FEATURES"] + P["DEPTH"] + [c for b in P["CURRENT_BLOCKS"] for c in P["OPT"][b]]
X = prep(D, COLS).to_numpy(); y = D["churn_next15"].to_numpy(); S = D["scoring_day"].to_numpy(); u = D["user_id"].to_numpy()
mon = pd.to_datetime(D["acquired"]).dt.month.to_numpy(); jul, aug = mon == 7, mon == 8
GB = lambda lr, leaves, msl, l2, it: (lambda: HistGradientBoostingClassifier(max_iter=it, learning_rate=lr, max_leaf_nodes=leaves,
                                                                             min_samples_leaf=msl, l2_regularization=l2, random_state=42))
GRID_GB = {"current (lr .05, 15 leaves, msl 50, l2 1, 300 it)": GB(0.05, 15, 50, 1.0, 300),
           "31 leaves": GB(0.05, 31, 50, 1.0, 300), "msl 200": GB(0.05, 15, 200, 1.0, 300), "31 leaves, msl 200": GB(0.05, 31, 200, 1.0, 300),
           "lr .1": GB(0.1, 15, 50, 1.0, 300), "lr .03, 1000 it": GB(0.03, 15, 50, 1.0, 1000),
           "63 leaves, msl 200": GB(0.05, 63, 200, 1.0, 300), "msl 100, l2 5": GB(0.05, 15, 100, 5.0, 300)}
LR = lambda C: (lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=C)))
GRID_LR = {"current (C 10)": LR(10), "C 1": LR(1), "C 0.1": LR(0.1)}
t0 = time.time()
# ---- stage 1: July only ----
fj = (u % 4)[jul]; Xj, yj, Sj = X[jul], y[jul], S[jul]
sel = []
for fam, grid in [("gradient boosting", GRID_GB), ("logistic regression", GRID_LR)]:
    for name, mk in grid.items():
        r = [scores(mk().fit(Xj[fj != f], yj[fj != f]).predict_proba(Xj[fj == f])[:, 1], yj[fj == f], Sj[fj == f]) for f in range(4)]
        m = pd.DataFrame(r).mean(); sel.append({"model": fam, "setting": name, **m[["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 10% precision %"]].round(4)})
        print(f"  stage 1 {fam:20s} {name:45s} PR-AUC {m['PR-AUC']:.4f} within {m['within-day PR-AUC']:.4f} ({time.time() - t0:.0f}s)", flush=True)
SEL = pd.DataFrame(sel)
print("\nSTAGE 1 (July joiners only, 4-fold):"); print(SEL.to_string(index=False))
best = {fam: g.sort_values("PR-AUC", ascending=False)["setting"].iloc[0] for fam, g in SEL.groupby("model")}
print("selected:", best)
# ---- stage 2: confirm on August ----
M = ["PR-AUC", "within-day PR-AUC", "ROC-AUC", "top 5% precision %", "top 5% recall %", "top 10% precision %", "top 10% recall %"]
NOISE = 0.0005
schemes = {"user_id % 4": u % 4, "random split": np.vectorize(dict(zip(np.unique(u), np.random.default_rng(11).integers(0, 4, len(np.unique(u))))).get)(u)}
for fam, grid in [("gradient boosting", GRID_GB), ("logistic regression", GRID_LR)]:
    cur = next(k for k in grid if k.startswith("current")); new = best[fam]
    if new == cur:
        print(f"\n{fam}: the current setting is already the best in stage 1 -> nothing to confirm"); continue
    rows = []
    for sch, fold in schemes.items():
        for f in range(4):
            te = aug & (fold == f); tr = fold != f
            for name in (cur, new):
                rows.append({"setting": name, "scheme": sch, "fold": f, **scores(grid[name]().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1], y[te], S[te])})
    R = pd.DataFrame(rows); a = R[R.setting == cur].set_index(["scheme", "fold"])[M]; b = R[R.setting == new].set_index(["scheme", "fold"])[M]
    d = b - a
    oot = {name: scores(grid[name]().fit(X[jul], y[jul]).predict_proba(X[aug])[:, 1], y[aug], S[aug]) for name in (cur, new)}
    oot_gain = oot[new]["within-day PR-AUC"] - oot[cur]["within-day PR-AUC"]
    wins_pr, wins_wd = int((d["PR-AUC"] > 0).sum()), int((d["within-day PR-AUC"] > 0).sum())
    worse = [k for k in M if d[k].mean() < -(NOISE if "AUC" in k else 0.05)]
    ok = wins_pr >= 6 and wins_wd >= 6 and d["PR-AUC"].mean() > 2 * NOISE and d["within-day PR-AUC"].mean() > 2 * NOISE and not worse and oot_gain > 0
    print(f"\nSTAGE 2 {fam}: '{new}' vs '{cur}' on August test customers (8 folds)")
    print(pd.concat({"current": a.mean(), "selected": b.mean(), "gain": d.mean()}, axis=1).round(4).to_string())
    print(f"folds better: PR-AUC {wins_pr}/8, within-day {wins_wd}/8 | out-of-time (train July, test August) within-day gain {oot_gain:+.4f} "
          f"(PR-AUC {oot[cur]['PR-AUC']:.4f} -> {oot[new]['PR-AUC']:.4f}) | worse: {worse or 'none'}")
    print("PASS" if ok else "FAIL", f"({time.time() - t0:.0f}s)")
