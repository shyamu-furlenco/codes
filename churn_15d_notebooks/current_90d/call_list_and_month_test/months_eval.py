"""Score the month data file the way the playground does: rules every (A), skip (C), refill (B) at a call share; per-checkpoint PR-AUC."""
import json, numpy as np, pandas as pd
from sklearn.metrics import average_precision_score
CP=[15,30,45,60,75]
def load(path='imp/churn_months90.json'):
    j=json.load(open(path)); D=pd.DataFrame(j['rows']); G=json.loads(next(m['value'] for m in j['meta'] if m['label']=='Groups')); return D,G
def evaluate(d,share=10,rule='skip'):
    L=d.ld.notna(); called=set(); calls=0; first={}
    for S in CP:
        c=f'p{S}'
        if c not in d: continue
        a=d[d[c].notna()]
        if rule=='every': pick=a[a[c]<=share]
        elif rule=='skip': pick=a[(a[c]<=share)&~a.index.isin(called)]
        else: n=int(np.floor(len(a)*share/100)); pick=a[~a.index.isin(called)].nsmallest(n,c)
        calls+=len(pick)
        for i in pick.index: first.setdefault(i,S)
        called|=set(pick.index)
    f=pd.Series(first,dtype=float); caught=f[L.reindex(f.index).values]; lead=d.ld.reindex(caught.index)-caught
    nc=len(called); n_ch=int(L.sum())
    aps=[average_precision_score((d.ld>=S)[d[f'p{S}'].notna()],-d[f'p{S}'].dropna()) for S in CP if f'p{S}' in d and d[f'p{S}'].notna().any() and (d.ld>=S)[d[f'p{S}'].notna()].any()]
    return {'joined':len(d),'churners':n_ch,'calls':calls,'customers_called':nc,'caught':len(caught),'precision_pct':round(100*len(caught)/max(nc,1),1),
            'recall_pct':round(100*len(caught)/max(n_ch,1),1),'caught_30plus':int((lead>=30).sum()),'caught_45plus':int((lead>=45).sum()),
            'median_days_early':float(lead.median()) if len(lead) else None,'pr_auc_checkpoint_mean':round(float(np.mean(aps)),3) if aps else None,'checkpoints':sum(f'p{S}' in d and d[f'p{S}'].notna().any() for S in CP)}
if __name__=='__main__':
    D,G=load()
    out=[]
    for g in G:
        for rule in ('every','skip','refill'):
            out.append({'group':g['name'],'status':g['status'],'rule':rule,**evaluate(D[D.m==g['name']],10,rule)})
    R=pd.DataFrame(out); pd.set_option('display.width',250); pd.set_option('display.max_columns',30); print(R.to_string(index=False)); R.to_csv('imp/months_eval_10.csv',index=False)
