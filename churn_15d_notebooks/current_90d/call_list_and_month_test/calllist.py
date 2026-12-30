"""Call-list view of churn_90d v1-90d (frozen: same features, gradient boosting, settings as in the notebook).
July = out-of-fold (4 folds by user_id % 4, model never saw the customer). Aug and Sep (joined 1-12 Sep) = trained on all July; out-of-time, not used for 90-day-specific choices (but Aug/Sep were seen in earlier 15d/45d work: v14 Jul->Aug, v20 blocks partly kept on a Jul+Aug->Sep test). October = the real untouched holdout (frozen/).
Budget = 10% of the customers still active at each checkpoint (15/30/45/60/75). Policies: A call the riskiest 10% every checkpoint (current reporting);
B no repeat calls, freed slots go to the next riskiest; C no repeat, fewer calls. A churner is 'caught' when called on/before the day they ask (request day 0..90)."""
import json, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from sklearn.metrics import average_precision_score, roc_auc_score
SHARE=float(sys.argv[1]) if len(sys.argv)>1 else 10
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
Dk=pd.read_pickle('dyn_v90all.pkl'); OPT=Dk['OPT']; DATA_END=pd.Timestamp(Dk['DATA_END'])
COLS=list(Dk['FEATURES'])+list(Dk['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions","product mix"] for f in OPT[b]]
FT=Dk['FT'].copy(); FT['m']=FT.acquired.dt.month
FT=FT[FT.acquired+pd.to_timedelta(FT.scoring_day,unit='D')<=DATA_END].reset_index(drop=True)
co=pd.read_csv('ja5/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); co['d']=(co.decision_day-co.acquired).dt.days; co['m']=co.acquired.dt.month
X=lambda d: prep(d,COLS).to_numpy()
out={}
for mname in MODELS:
    jul=FT[FT.m==7].copy(); jul['p']=np.nan; g=jul.user_id%4
    for k in range(4):
        tr=(g!=k)&jul.label_final; m=MODELS[mname]().fit(X(jul[tr]),jul.churn_next[tr]); jul.loc[g==k,'p']=m.predict_proba(X(jul[g==k]))[:,1]
    full=MODELS[mname]().fit(X(FT[(FT.m==7)&FT.label_final]),FT.churn_next[(FT.m==7)&FT.label_final])
    aug=FT[FT.m==8].copy(); aug['p']=full.predict_proba(X(aug))[:,1]
    sep=FT[(FT.m==9)&(FT.acquired<=pd.Timestamp('2026-09-12'))].copy(); sep['p']=full.predict_proba(X(sep))[:,1]
    out[mname]={'July (out-of-fold)':(jul,co[co.m==7]),'August (out-of-time)':(aug,co[co.m==8]),'September 1-12 (out-of-time)':(sep,co[(co.m==9)&(co.acquired<=pd.Timestamp('2026-09-12'))])}
rng=np.random.default_rng(0)
def simulate(T,cm,policy):
    T=T.assign(tb=rng.random(len(T))).sort_values(['scoring_day','p','tb'],ascending=[True,False,False])
    called=set(); calls=[]; rows=[]
    for S,g in T.groupby('scoring_day',sort=True):
        n=int(np.floor(len(g)*SHARE/100))
        if policy=='A': pick=g.head(n)
        elif policy=='B': pick=g[~g.user_id.isin(called)].head(n)
        else: pick=g.head(n); pick=pick[~pick.user_id.isin(called)]
        called|=set(pick.user_id); calls.append(pick[['user_id','scoring_day','churn_next']])
        y=pick.churn_next.to_numpy(); rows.append({'checkpoint':int(S),'active':len(g),'calls':len(pick),'list precision %':round(100*y.mean(),1) if len(y) else np.nan,
            'base rate %':round(100*g.churn_next.mean(),1)})
    C=pd.concat(calls); ch=cm.d[(cm.d>=0)&(cm.d<=90)]; C['req']=C.user_id.map(ch)
    first=C[C.req.notna()&(C.scoring_day<=C.req)].groupby('user_id').scoring_day.min(); lead=ch.reindex(first.index)-first
    scored_ch=ch[ch>=15]; nC=C.user_id.nunique()
    s={'calls':len(C),'customers called':nC,'repeat calls %':round(100*(1-nC/len(C)),1),'churners (90d)':len(ch),'churners asking day 15+':len(scored_ch),
       'caught':len(first),'recall % (day 15+)':round(100*len(first)/max(len(scored_ch),1),1),'customer precision %':round(100*len(first)/max(nC,1),1),
       'useful calls per 100':round(100*C.churn_next.mean(),1),'caught 30+ days early':int((lead>=30).sum()),'caught 45+ days early':int((lead>=45).sum()),'median days early':float(lead.median())}
    return s,pd.DataFrame(rows)
summ=[]; cps=[]; model_rows=[]
for mname,cohorts in out.items():
    for cname,(T,cm) in cohorts.items():
        y=T.churn_next.to_numpy()
        model_rows.append({'model':mname,'cohort':cname,'rows':len(T),'customers':T.user_id.nunique(),'PR-AUC':round(average_precision_score(y,T.p),3),'ROC-AUC':round(roc_auc_score(y,T.p),3),
            'base %':round(100*y.mean(),1),'per-checkpoint PR-AUC (mean)':round(T.groupby('scoring_day').apply(lambda g: average_precision_score(g.churn_next,g.p)).mean(),3)})
        for pol in 'ABC':
            s,cp=simulate(T,cm,pol); summ.append({'model':mname,'cohort':cname,'policy':pol,**s}); cps.append(cp.assign(model=mname,cohort=cname,policy=pol))
pd.set_option('display.width',320); pd.set_option('display.max_columns',40)
M=pd.DataFrame(model_rows); S=pd.DataFrame(summ); CP=pd.concat(cps)
print(f'DATA_END {DATA_END.date()} | budget {SHARE:g}% of active customers per checkpoint\n'); print('RANKING QUALITY'); print(M.to_string(index=False))
print('\nCALL LIST OUTCOMES (A = call riskiest every checkpoint, B = no repeat + refill, C = no repeat, fewer calls)'); print(S.to_string(index=False))
print('\nPER CHECKPOINT (gradient boosting)'); print(CP[CP.model=='gradient boosting'].pivot_table(index=['cohort','checkpoint'],columns='policy',values=['calls','list precision %','base rate %']).round(1).to_string())
tag=f'{SHARE:g}'; M.to_csv(f'imp/calllist_models_{tag}.csv',index=False); S.to_csv(f'imp/calllist_summary_{tag}.csv',index=False); CP.to_csv(f'imp/calllist_checkpoints_{tag}.csv',index=False)
