"""Evaluation for the top-10% precision plan. Scores are always on held-out JULY customers (12 folds: user_id % 4 + 2 random
customer splits) and, out of time, on September joiners. Precision/recall at 1, 2, 5, 10, 20% per customer-week (one cut over the
test rows) and per customer (a customer is flagged if any of their weeks is inside the cut; leaver = any week labelled 1)."""
import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from sklearn.metrics import average_precision_score
nb=json.load(open('out50/churn_45d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
COLS=json.load(open('imp/cols.json')); KS=(0.01,0.02,0.05,0.10,0.20)
FT=pd.read_pickle('dyn_v51jas.pkl')['FT']; FT=FT[FT.label_final].reset_index(drop=True)
MON=FT.acquired.dt.month.to_numpy(); Y=FT.churn_next.to_numpy(); U=FT.user_id.to_numpy()
jul=MON==7; ju=np.unique(U[jul]); SCH={'uid':U%4}
for seed in (11,22):
    m_=dict(zip(ju,np.random.default_rng(seed).integers(0,4,len(ju)))); SCH[seed]=np.array([m_.get(x,-1) for x in U])
def metrics(p,y,u):
    out={'pr_auc':average_precision_score(y,p)}
    order=np.lexsort((np.random.default_rng(42).random(len(p)),-p)); rank=np.empty(len(p)); rank[order]=np.arange(len(p))
    cl=pd.Series(y).groupby(u).max()
    for k in KS:
        sel=rank<round(k*len(p)); h=y[sel].sum(); t=int(100*k)
        out[f'p{t}']=100*h/sel.sum(); out[f'r{t}']=100*h/y.sum()
        fc=pd.Series(sel).groupby(u).max(); out[f'cp{t}']=100*(fc&cl).sum()/fc.sum(); out[f'cr{t}']=100*(fc&cl).sum()/cl.sum()
    return out
def run(X, model, train_months=(7,), extra_fit=None):
    """12-fold on July customers; non-July months in train_months always train. Returns list of fold metric dicts."""
    res=[]; inm=np.isin(MON,train_months)
    for sch,fold in SCH.items():
        for f in range(4):
            te=jul&(fold==f); tr=inm&~te
            mdl=MODELS[model]().fit(X[tr],Y[tr]); p=mdl.predict_proba(X[te])[:,1]
            res.append(metrics(p,Y[te],U[te]))
    return res
def oot(X, model, train_months=(7,8), test_month=9):
    tr=np.isin(MON,train_months); te=MON==test_month
    p=MODELS[model]().fit(X[tr],Y[tr]).predict_proba(X[te])[:,1]; return metrics(p,Y[te],U[te])
def summary(res): return {k:np.mean([r[k] for r in res]) for k in res[0]}
SHOW=['p1','p2','p5','p10','p20','r10','cp10','cr10','cp20','pr_auc']
def fmt(d): return ' '.join(f"{k}={d[k]:.3f}" if k=='pr_auc' else f"{k}={d[k]:.2f}" for k in SHOW)
