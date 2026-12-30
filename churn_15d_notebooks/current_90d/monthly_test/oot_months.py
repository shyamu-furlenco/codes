"""Train churn_90d v1-90d (gradient boosting) on all July 2026 joiners, test on Aug / Sep / Oct / Nov joiners at the checkpoints they
have reached by DATA_END. Aug outcomes are final; Sep final for joiners up to ~12 Sep; Oct / Nov = early read (returns asked so far)."""
import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from sklearn.metrics import average_precision_score, roc_auc_score
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
Dk=pd.read_pickle('dyn_v90all.pkl'); OPT=Dk['OPT']; DATA_END=pd.Timestamp(Dk['DATA_END'])
COLS=list(Dk['FEATURES'])+list(Dk['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions","product mix"] for f in OPT[b]]
FT=Dk['FT'].copy(); FT['m']=FT.acquired.dt.month
FT=FT[FT.acquired+pd.to_timedelta(FT.scoring_day,unit='D')<=DATA_END].reset_index(drop=True)      # checkpoint already reached
tr=(FT.m==7)&FT.label_final
mdl=MODELS['gradient boosting']().fit(prep(FT[tr],COLS).to_numpy(),FT.churn_next[tr].to_numpy())
co=pd.read_csv('ja5/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); co['d']=(co.decision_day-co.acquired).dt.days
co['m']=co.acquired.dt.month
SH=[1,2,5,10,20]; rows_cp=[]; rows_cu=[]; rows_lead=[]
for m in (8,9,'9f',10,11):
    T=FT[(FT.m==m)].copy() if m!='9f' else FT[(FT.m==9)&(FT.acquired<=pd.Timestamp('2026-09-12'))].copy(); T['p']=mdl.predict_proba(prep(T,COLS).to_numpy())[:,1]
    T['pct']=100*T.groupby('scoring_day')['p'].rank(ascending=False,method='first')/T.groupby('scoring_day')['p'].transform('size')
    cm=co[co.m==m] if m!='9f' else co[(co.m==9)&(co.acquired<=pd.Timestamp('2026-09-12'))]; ch=cm.d[(cm.d>=0)&(cm.d<=90)]                     # churners observed so far
    status={8:'final',9:'partly final','9f':'final (joined 1-12 Sep)',10:'early read',11:'early read'}[m]
    for S,g in T.groupby('scoring_day'):
        y=g.churn_next.to_numpy(); r={'month':m,'status':status,'checkpoint':int(S),'active':len(g),'future churners':int(y.sum()),
            'PR-AUC':round(average_precision_score(y,g.p),3) if y.sum() else np.nan,'ROC-AUC':round(roc_auc_score(y,g.p),3) if 0<y.sum()<len(y) else np.nan}
        for k in SH:
            f=(g.pct<=k).to_numpy(); tp=(f&(y==1)).sum()
            r[f'p{k}']=round(100*tp/max(f.sum(),1),1); r[f'r{k}']=round(100*tp/max(y.sum(),1),1); r[f'a{k}']=round(100*(tp+((~f)&(y==0)).sum())/len(y),1)
        rows_cp.append(r)
    T['req']=T.user_id.map(ch)
    for k in SH:
        fl=T[(T.pct<=k)&(T.req.isna()|(T.scoring_day<=T.req))]
        first=fl[fl.req.notna()].groupby('user_id').scoring_day.min(); lead=ch.reindex(first.index)-first
        fc=fl.user_id.nunique(); tp=len(first); n=len(cm); nch=len(ch); tn=n-fc-(nch-tp)
        rows_cu.append({'month':m,'status':status,'share %':k,'joined':n,'churned so far':nch,'flagged':fc,'caught':tp,'precision %':round(100*tp/max(fc,1),1),
            'recall %':round(100*tp/max(nch,1),1),'accuracy %':round(100*(tp+tn)/n,1),'30+ days early':int((lead>=30).sum()),'45+ days early':int((lead>=45).sum()),
            'median days early':float(lead.median()) if tp else np.nan})
        if k==10: rows_lead.append(pd.cut(lead,[-1,4,9,14,19,24,29,34,39,44,49,54,59,64,69,74,999],labels=['0-4','5-9','10-14','15-19','20-24','25-29','30-34','35-39','40-44','45-49','50-54','55-59','60-64','65-69','70-74','75+']).value_counts().sort_index().rename(m))
CP=pd.DataFrame(rows_cp); CU=pd.DataFrame(rows_cu); LD=pd.concat(rows_lead,axis=1)
pd.set_option('display.width',300); pd.set_option('display.max_columns',40)
print('DATA_END',DATA_END.date(),'| trained on',int(tr.sum()),'July rows')
print('\nPER CUSTOMER'); print(CU.to_string(index=False))
print('\nPER CHECKPOINT (precision / recall / accuracy at the riskiest k% of that month\'s active customers)'); print(CP.to_string(index=False))
print('\nCAUGHT CHURNERS BY DAYS EARLY at 10%'); print(LD.to_string())
CP.to_csv('imp/oot_months_checkpoint.csv',index=False); CU.to_csv('imp/oot_months_customer.csv',index=False); LD.to_csv('imp/oot_months_lead.csv')
