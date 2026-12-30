"""Freeze churn_90d v1-90d for the October holdout (decided 21-Dec-2026, before any October outcome is final).
Model: gradient boosting (notebook MODEL HELPERS), trained on all July 2026 joiners with final labels, data to 17-Dec-2026.
Pre-registered test: October 2026 joiners, once final (~mid-Feb 2027). Primary metric: riskiest 10% of active customers per checkpoint,
skip customers already called (policy C) -> customers called, churners caught / all 90-day churners, customer precision, caught 30+ days before asking."""
import json, hashlib, joblib, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
Dk=pd.read_pickle('dyn_v90all.pkl'); OPT=Dk['OPT']
COLS=list(Dk['FEATURES'])+list(Dk['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions","product mix"] for f in OPT[b]]
FT=Dk['FT']; tr=(FT.acquired.dt.month==7)&FT.label_final
mdl=MODELS['gradient boosting']().fit(prep(FT[tr],COLS).to_numpy(),FT.churn_next[tr].to_numpy())
joblib.dump(mdl,'frozen/gb_july_v1-90d.joblib')
h=lambda f: hashlib.sha256(open(f,'rb').read()).hexdigest()
man={'frozen_on':'2026-12-21','model':'gradient boosting (HistGradientBoostingClassifier, notebook MODEL HELPERS)','version':'churn_90d v1-90d',
 'train':'July 2026 joiners, label_final rows','train_rows':int(tr.sum()),'data_end':str(pd.Timestamp(Dk['DATA_END']).date()),'n_features':len(COLS),'features':COLS,
 'holdout':'October 2026 joiners, evaluate when all have day 90 + 6-day label wait (~mid-Feb 2027)',
 'primary_metric':'policy C at 10%: riskiest 10% of active customers at checkpoints 15/30/45/60/75, skip already-called; report customers called, caught / all 90-day churners, customer precision, caught 30+ and 45+ days before asking',
 'reference_results':{'July out-of-fold':{'calls':3922,'caught':1463,'churners':2960,'precision_pct':37.3,'caught_30plus':723},
                      'August out-of-time':{'calls':3449,'caught':1284,'churners':2621,'precision_pct':37.2,'caught_30plus':667},
                      'September 1-12 out-of-time':{'calls':1558,'caught':584,'churners':1161,'precision_pct':37.5,'caught_30plus':304}},
 'sha256':{f:h(f) for f in ['frozen/gb_july_v1-90d.joblib','imp/calllist.py','frozen/freeze.py','out90/churn_90d_model.ipynb','dyn_v90all.pkl']}}
json.dump(man,open('frozen/MANIFEST.json','w'),indent=1); print(json.dumps({k:v for k,v in man.items() if k!='features'},indent=1))
