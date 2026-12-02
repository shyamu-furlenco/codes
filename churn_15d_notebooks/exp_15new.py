"""Strict test of new behaviour groups on top of v13 (15-day target), judged on PRECISION AT THE TOP (one cutoff across all days).
Pass rule (fixed before results), for BOTH LR and GB:
  * top-2% precision (one cutoff) better on >= 9 of 12 folds
  * mean top-2% precision gain > 2 x noise (largest mean |gain| of 3 groups of random features)
  * no mean drop in PR-AUC or within-day PR-AUC beyond noise
  * out-of-time (train July, test August): top-2% precision better"""
import json, pickle, warnings, time, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); pd.set_option("display.width", 260)
P = pickle.load(open("dyn_r_ja.pkl", "rb"))
exec(next("".join(c["source"]) for c in json.load(open("out12/churn_15d_model.ipynb"))["cells"] if "#  MODEL HELPERS" in "".join(c["source"])))
from ev15_feat import FAM15
D = pd.read_pickle("diag_D.pkl").merge(pd.read_pickle("ev15_F.pkl"), on=["user_id", "scoring_day"], how="left")
REF = json.load(open("diag_cols.json"))
rng = np.random.default_rng(7)
for r in range(3):
    for j in range(2): D[f"noise{r}_{j}"] = rng.poisson(0.3, len(D))
fam = lambda f: [f"{f}_events", f"{f}_days_since_last"]
GROUPS = {f: fam(f) for f in FAM15}
GROUPS["ALL churner-side (help, buyout, offers, bundle, autopay off, refunds)"] = sum([fam(f) for f in ["help_dispute", "buyout_pricing", "renewal_offers", "bundle_break", "autopay_off", "refunds"]], [])
GROUPS["ALL stayer-side (renewal commit, autopay accept, plan merge, care)"] = sum([fam(f) for f in ["renewal_commit", "autopay_accept", "plan_merge", "care_addon"]], [])
GROUPS["ALL 10 groups"] = sum([fam(f) for f in FAM15], [])
GROUPS.update({f"null {r}": [f"noise{r}_{j}" for j in range(2)] for r in range(3)})
y = D.churn_next15.to_numpy(); S = D.scoring_day.to_numpy(); u = D.user_id.to_numpy(); uniq = np.unique(u)
SCHEMES = {"user_id % 4": u % 4}
for seed in (11, 22):
    m_ = dict(zip(uniq, np.random.default_rng(seed).integers(0, 4, len(uniq)))); SCHEMES[f"random {seed}"] = np.vectorize(m_.get)(u)
def top_prec(p, yy, k):
    sel = p >= np.quantile(p, 1 - k); return 100 * yy[sel].mean()
def sc(p, yy, ss):
    s_ = scores(p, yy, ss)
    return {"top 1% precision": top_prec(p, yy, .01), "top 2% precision": top_prec(p, yy, .02), "top 5% precision": top_prec(p, yy, .05),
            "PR-AUC": s_["PR-AUC"], "within-day PR-AUC": s_["within-day PR-AUC"]}
def cv(cols):
    X = prep(D, cols).to_numpy(); rows = []
    for sch, fold in SCHEMES.items():
        for m_name, make in MODELS.items():
            for f in range(4):
                te = fold == f; p = make().fit(X[~te], y[~te]).predict_proba(X[te])[:, 1]
                rows.append({"scheme": sch, "model": m_name, "fold": f, **sc(p, y[te], S[te])})
    return pd.DataFrame(rows).set_index(["scheme", "model", "fold"])
mon = D.acquired.dt.month.to_numpy(); tr, te = mon == 7, mon == 8
def oot(cols):
    X = prep(D, cols).to_numpy(); return {m: sc(mk().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1], y[te], S[te]) for m, mk in MODELS.items()}
t0 = time.time(); base = cv(REF); ob = oot(REF); print(f"base done {time.time()-t0:.0f}s", flush=True)
KEY = list(base.columns); res, ores = {}, {}
for g, cols in GROUPS.items():
    res[g] = cv(REF + cols) - base; ores[g] = oot(REF + cols); print(f"  done {g} {time.time()-t0:.0f}s", flush=True)
nz = {k: max(abs(res[g].groupby("model")[k].mean()).max() for g in GROUPS if g.startswith("null")) for k in KEY}
print("\nNOISE (largest mean |gain| from random features):", {k: round(v, 4) for k, v in nz.items()})
rows = []
for g in GROUPS:
    for m in MODELS:
        dm = res[g].xs(m, level="model"); mean = dm.mean(); wins = int((dm["top 2% precision"] > 0).sum())
        og = ores[g][m]["top 2% precision"] - ob[m]["top 2% precision"]
        ok = mean["PR-AUC"] > -nz["PR-AUC"] and mean["within-day PR-AUC"] > -nz["within-day PR-AUC"]
        rows.append({"group": g, "model": m, "folds better (of 12)": wins, "top2 prec gain (pts)": round(mean["top 2% precision"], 2),
                     "top1 prec gain": round(mean["top 1% precision"], 2), "top5 prec gain": round(mean["top 5% precision"], 2),
                     "PR-AUC gain": round(mean["PR-AUC"], 4), "within-day gain": round(mean["within-day PR-AUC"], 4),
                     "OOT top2 gain": round(og, 2), "OOT top1 gain": round(ores[g][m]["top 1% precision"] - ob[m]["top 1% precision"], 2),
                     "pass": wins >= 9 and mean["top 2% precision"] > 2 * nz["top 2% precision"] and ok and og > 0})
R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv("exp_15new_results.csv", index=False)
print("\nVERDICT (both models must pass):"); print(R.groupby("group", sort=False)["pass"].all().to_string())
print("\nv13 reference, mean of 12 folds:"); print(base.groupby("model").mean().round(4).to_string())
print("v13 out-of-time:", {m: {k: round(v, 3) for k, v in d.items()} for m, d in ob.items()})
