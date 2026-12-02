"""All scores for the 45-day model (target: churn request between scoring day S and day 45 after joining; S = 14..42).
usage: eval45.py <comma-separated group names to add to the base, or 'none'>"""
import json, pickle, sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); pd.set_option("display.width", 260)
P = pickle.load(open("dyn_r_ja.pkl", "rb"))
exec(next("".join(c["source"]) for c in json.load(open("out12/churn_15d_model.ipynb"))["cells"] if "#  MODEL HELPERS" in "".join(c["source"])))
FT = P["FT"]; D = FT[FT["label_final"] & (FT["scoring_day"] <= 42)].reset_index(drop=True)
D["y45"] = D["decision_day_n"].between(D["scoring_day"], 45).astype(int)
for f_ in ["f45_F.pkl", "tk_F.pkl"]:
    D = D.merge(pd.read_pickle(f_), on=["user_id", "scoring_day"], how="left")
BASE = P["FEATURES"] + P["DEPTH"] + [c for b in P["CURRENT_BLOCKS"] for c in P["OPT"][b]]
fam = lambda f: [f"{f}_events", f"{f}_days_since_last"]
GROUPS = {"E1": fam("help_exit"), "E2": fam("address"), "E3": fam("renewal_browse") + fam("vas") + fam("account") + fam("refunds"),
          "P1": ["mix_appliance_items", "mix_mattress_bed_items", "mix_categories", "mix_furniture_only"], "T1": ["ticket_return", "ticket_service"]}
add = [] if sys.argv[1] == "none" else [c for g in sys.argv[1].split(",") for c in GROUPS[g]]
y = D["y45"].to_numpy(); S = D["scoring_day"].to_numpy(); u = D["user_id"].to_numpy(); fold = u % 4
mon = D["acquired"].dt.month.to_numpy()


def oof(cols, make):
    X = prep(D, cols).to_numpy(); p = np.zeros(len(y))
    for f in range(4): p[fold == f] = make().fit(X[fold != f], y[fold != f]).predict_proba(X[fold == f])[:, 1]
    return p, X


res, PRED = [], {}
for name, cols in [("base (v13 features)", BASE), (f"FINAL (base + {sys.argv[1]})", BASE + add)]:
    for m_name, make in MODELS.items():
        p, X = oof(cols, make); PRED[(name, m_name)] = p
        s_ = scores(p, y, S)
        tr, te = mon == 7, mon == 8
        po = make().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]; so = scores(po, y[te], S[te])
        res.append({"features": name, "model": m_name, "n features": len(cols), **{k: round(v, 4) for k, v in s_.items()},
                    "top 10% lift": round(s_["top 10% precision %"] / 100 / y.mean(), 2),
                    "OUT-OF-TIME Jul->Aug PR-AUC": round(so["PR-AUC"], 4), "OUT-OF-TIME top 10% precision %": round(so["top 10% precision %"], 2)})
rng = np.random.default_rng(42)
rule = (D["return_deepest_step"] * 1000 - D["return_days_since_deepest"].clip(upper=999)).to_numpy(float)
for name, p in [("benchmark: random", rng.random(len(y))), ("benchmark: simple rule", rule)]:
    s_ = scores(p, y, S); res.append({"features": name, "model": "no model", **{k: round(v, 4) for k, v in s_.items()},
                                      "top 10% lift": round(s_["top 10% precision %"] / 100 / y.mean(), 2)})
R = pd.DataFrame(res)
print(f"TARGET: churn request between the scoring day and day 45 after joining | rows {len(y):,} ({len(np.unique(u)):,} customers), "
      f"churn {100*y.mean():.2f}% | 4-fold out-of-fold | always-no-churn accuracy {100*(1-y.mean()):.2f}%\n")
print(R.set_index(["features", "model"]).T.to_string())
best_name = f"FINAL (base + {sys.argv[1]})"
best_m = max(MODELS, key=lambda m: average_precision_score(y, PRED[(best_name, m)])); p = PRED[(best_name, best_m)]
print(f"\nFINAL model, best type = {best_m}. BY SCORING DAY:")
rows = []
for s in sorted(set(S)):
    m = S == s; ss = scores(p[m], y[m], S[m]); pb = PRED[("base (v13 features)", best_m)][m]; sb = scores(pb, y[m], S[m])
    rows.append({"score on day": s, "predicts days": f"{s}-45", "customers": int(m.sum()), "churn %": round(100*y[m].mean(), 2),
                 "PR-AUC": round(ss["PR-AUC"], 3), "(base)": round(sb["PR-AUC"], 3), "ROC-AUC": round(ss["ROC-AUC"], 3),
                 "top 5% precision %": round(ss["top 5% precision %"], 1), "top 10% precision %": round(ss["top 10% precision %"], 1),
                 "top 10% recall %": round(ss["top 10% recall %"], 1), "lift": round(ss["top 10% precision %"]/100/y[m].mean(), 1)})
print(pd.DataFrame(rows).to_string(index=False))
for label, m in [("ALL SCORING DAYS (every weekly score)", np.ones(len(y), bool)), ("ONE SCORE PER CUSTOMER ON DAY 14 -> leave by day 45?", S == 14)]:
    o = np.argsort(-p[m]); yy = y[m]; r = []
    for fr in [0.01, 0.02, 0.05, 0.10, 0.20]:
        k = max(1, int(fr * len(yy))); h = int(yy[o[:k]].sum())
        r.append({"call the riskiest": f"{100*fr:.0f}%", "calls": k, "precision %": round(100*h/k, 1), "recall %": round(100*h/yy.sum(), 1),
                  "lift": round(h/k/yy.mean(), 1), "churners reached": h})
    print(f"\nCALL LISTS, {label} ({best_m}):"); print(pd.DataFrame(r).to_string(index=False))
cal = pd.DataFrame({"band": pd.qcut(p, [0, .5, .8, .9, .95, .99, 1.0], duplicates="drop"), "p": p, "y": y}).groupby("band", observed=True).agg(
    rows=("y", "size"), predicted_pct=("p", lambda v: round(100 * v.mean(), 2)), actual_pct=("y", lambda v: round(100 * v.mean(), 2)))
print(f"\nCALIBRATION ({best_m}): predicted vs actual 45-day churn by risk band"); print(cal.to_string())
if add:
    Xf = prep(D, BASE + add)
    gb = MODELS["gradient boosting"]().fit(Xf.to_numpy(), y)
    from sklearn.inspection import permutation_importance
    sub = np.random.default_rng(1).choice(len(y), 40000, replace=False)
    pi = permutation_importance(gb, Xf.to_numpy()[sub], y[sub], scoring="average_precision", n_repeats=3, random_state=1)
    imp = pd.Series(pi.importances_mean, index=BASE + add).sort_values(ascending=False)
    print("\nTOP 12 FEATURES (gradient boosting, PR-AUC drop when shuffled):"); print(imp.head(12).round(4).to_string())
R.to_csv(f"eval45_{sys.argv[1].replace(',', '_')}.csv", index=False)
