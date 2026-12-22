"""Precision / recall grid per test group: call share (1,2,5,10,20%) x flagged at least N days before asking (0,15,30,45,60), for each calling rule.
Precision = churners flagged >= N days before asking / customers called; recall = same churners / all churners in the group (asked within 90 days, so far for early reads)."""
import numpy as np, pandas as pd, json
from months_eval import load, CP
SHARES=[1,2,5,10,20]; LEADS=[0,15,30,45,60]
def sim(d,share,rule):
    called=set(); calls=0; first={}
    for S in CP:
        c=f'p{S}'
        if c not in d or not d[c].notna().any(): continue
        a=d[d[c].notna()]
        if rule=='every': pick=a[a[c]<=share]
        elif rule=='skip': pick=a[(a[c]<=share)&~a.index.isin(called)]
        else: pick=a[~a.index.isin(called)].nsmallest(int(np.floor(len(a)*share/100)),c)
        calls+=len(pick)
        for i in pick.index: first.setdefault(i,S)
        called|=set(pick.index)
    return first,calls
if __name__=='__main__':
    D,G=load(); out=[]
    for g in G:
        d=D[D.m==g['name']]; nch=int(d.ld.notna().sum())
        for rule in ('skip','every','refill'):
            for s in SHARES:
                first,calls=sim(d,s,rule); f=pd.Series(first,dtype=float); lead=(d.ld.reindex(f.index)-f).dropna()
                r={'group':g['name'],'status':g['status'],'rule':rule,'share_pct':s,'calls':calls,'customers_called':len(f),'churners':nch}
                for N in LEADS:
                    c=int((lead>=N).sum()); r[f'caught_{N}']=c; r[f'precision_{N}']=round(100*c/max(len(f),1),1); r[f'recall_{N}']=round(100*c/max(nch,1),1)
                out.append(r)
    R=pd.DataFrame(out); R.to_csv('imp/months_grid.csv',index=False)
    pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
    print(R[(R.rule=='skip')&R.group.isin(['August','September 1-12'])][['group','share_pct','customers_called']+[f'precision_{N}' for N in LEADS]+[f'recall_{N}' for N in LEADS]].to_string(index=False))
