"""Strict test of return-dynamics feature groups on top of v11.1. usage: exp_dyn.py dyn_<tag>.pkl
Pass rule (set before any result): for BOTH logistic regression and gradient boosting
  * within-day PR-AUC better than v11.1 on >= 9 of 12 folds (3 fold schemes x 4 folds)
  * mean within-day gain > 2 x the noise level (largest mean |gain| of 3 groups of random features)
  * no mean drop in PR-AUC, top-5% or top-10% precision beyond the noise level
  * out-of-time (train July, test August): within-day PR-AUC better"""
import json, pickle, sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); pd.set_option("display.width", 250)
P = pickle.load(open(sys.argv[1], "rb")); NEVER = P["NEVER"]
helpers = next("".join(c["source"]) for c in json.load(open("out11/churn_15d_model.ipynb"))["cells"] if "#  MODEL HELPERS" in "".join(c["source"]))
exec(helpers)                                                     # prep, top_k, within_day, MODELS, METRICS, scores (the notebook's own)
FT = P["FT"]; D = FT[FT["label_final"]].reset_index(drop=True)
D = D[D["scoring_day"] <= 42].reset_index(drop=True)
D["churn_next15"] = D["decision_day_n"].between(D["scoring_day"], 45).astype(int)   # TARGET: churn request between S and day 45
keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"})
REF = P["FEATURES"] + P["DEPTH"] + [c for b in P["CURRENT_BLOCKS"] for c in P["OPT"][b]]

# ---------- new 45-day features (f45_feat.py) + return-intent / service tickets (tk_feat.py), as of S ----------
for f_ in ["f45_F.pkl", "tk_F.pkl"]:
    D = D.merge(pd.read_pickle(f_), on=["user_id", "scoring_day"], how="left")
rng = np.random.default_rng(7)
for r in range(3):
    for j in range(3): D[f"noise{r}_{j}"] = rng.poisson(0.3, len(D))
fam = lambda f: [f"{f}_events", f"{f}_days_since_last"]
E1, E2 = fam("help_exit"), fam("address")
E3 = fam("renewal_browse") + fam("vas") + fam("account") + fam("refunds")
P1 = ["mix_appliance_items", "mix_mattress_bed_items", "mix_categories", "mix_furniture_only"]
T1 = ["ticket_return", "ticket_service"]
GROUPS = {"E1 help & exit admin": E1, "E2 address page": E2, "E3 engagement pages": E3, "P1 product mix": P1, "T1 return / service tickets": T1,
          "ALL new groups": E1 + E2 + E3 + P1 + T1, **{f"null {r}": [f"noise{r}_{j}" for j in range(3)] for r in range(3)}}

# ---------- 12 folds: 3 schemes x 4 ----------
y = D["churn_next15"].to_numpy(); S = D["scoring_day"].to_numpy(); u = D["user_id"].to_numpy()
uniq = np.unique(u)
SCHEMES = {"user_id % 4": u % 4}
for seed in (11, 22):
    m_ = dict(zip(uniq, np.random.default_rng(seed).integers(0, 4, len(uniq)))); SCHEMES[f"random split {seed}"] = np.vectorize(m_.get)(u)
def cv(cols):
    X = prep(D, cols); rows = []
    for sch, fold in SCHEMES.items():
        for m_name, make in MODELS.items():
            for f in range(4):
                te = fold == f
                p = make().fit(X[~te], y[~te]).predict_proba(X[te])[:, 1]
                rows.append({"scheme": sch, "model": m_name, "fold": f, **scores(p, y[te], S[te])})
    return pd.DataFrame(rows).set_index(["scheme", "model", "fold"])
print(f"TARGET = churn between S and day 45 | rows {len(D):,}, churn {100 * y.mean():.2f}%, data to {P['DATA_END']:%d-%b-%Y}; reference = v11.1 ({len(REF)} features)")
base = cv(REF)
KEY = ["within-day PR-AUC", "PR-AUC", "ROC-AUC", "top 5% precision %", "top 10% precision %", "top 10% recall %"]
res = {}
for g, cols in GROUPS.items():
    diff = cv(REF + cols)[KEY] - base[KEY]; res[g] = diff
    print(f"  done {g}", flush=True)
noise = max(abs(res[g].groupby("model")["within-day PR-AUC"].mean()).max() for g in GROUPS if g.startswith("null"))
noise_m = {k: max(abs(res[g].groupby("model")[k].mean()).max() for g in GROUPS if g.startswith("null")) for k in KEY}
print(f"\nNOISE LEVEL (largest mean within-day gain from random features): {noise:.4f}; pass needs > {2 * noise:.4f}")
# out-of-time: train July joiners, test August joiners
mon = pd.to_datetime(D["acquired"]).dt.month.to_numpy(); tr, te = mon == 7, mon == 8
def oot(cols):
    X = prep(D, cols); return {m: scores(mk().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1], y[te], S[te]) for m, mk in MODELS.items()}
o_base = oot(REF) if tr.any() and te.any() else None
rows = []
for g, cols in GROUPS.items():
    d_ = res[g]; o_ = oot(REF + cols) if o_base else None
    for m in MODELS:
        dm = d_.xs(m, level="model"); mean = dm.mean()
        wins = int((dm["within-day PR-AUC"] > 0).sum())
        ok_drop = all(mean[k] > -noise_m[k] for k in ["PR-AUC", "top 5% precision %", "top 10% precision %"])
        oot_gain = (o_[m]["within-day PR-AUC"] - o_base[m]["within-day PR-AUC"]) if o_base else np.nan
        rows.append({"group": g, "model": m, "folds better (of 12)": wins, "within-day gain": round(mean["within-day PR-AUC"], 4),
                     "PR-AUC gain": round(mean["PR-AUC"], 4), "ROC gain": round(mean["ROC-AUC"], 4),
                     "top5 prec gain": round(mean["top 5% precision %"], 2), "top10 prec gain": round(mean["top 10% precision %"], 2),
                     "top10 recall gain": round(mean["top 10% recall %"], 2), "OOT within-day gain": round(oot_gain, 4),
                     "pass (this model)": wins >= 9 and mean["within-day PR-AUC"] > 2 * noise and ok_drop and oot_gain > 0})
R = pd.DataFrame(rows)
print(R.to_string(index=False))
verdict = R.groupby("group")["pass (this model)"].all()
print("\nVERDICT (must pass for both models):"); print(verdict.to_string())
print("\nv11.1 reference, mean of 12 folds:"); print(base.groupby("model")[KEY].mean().round(4).to_string())
if o_base: print("\nv11.1 out-of-time (train July, test August):", {m: round(v["within-day PR-AUC"], 4) for m, v in o_base.items()})
R.to_csv(sys.argv[1].replace(".pkl", "_results.csv"), index=False)
