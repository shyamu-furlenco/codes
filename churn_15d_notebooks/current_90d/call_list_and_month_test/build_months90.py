"""Month-by-month test data for the Churn Model Playground (churn_90d v1-90d, gradient boosting, data to 17-Dec-2026).
July = out-of-fold (4 customer folds by user_id % 4). August..November = one model trained on all July joiners with final labels, never refit.
One row per joiner (no user_id): m = test group, f = 1 if its outcomes are final, pNN = risk rank (%) among that group's customers still active at checkpoint NN (lower = riskier),
ld = day after joining they asked to return everything (0-90), null if they had not asked within 90 days (or not yet, for open months).
Groups whose 90 days (+6-day label wait) had not passed by 17-Dec are an early read: churners counted so far only."""
import json, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
Dk=pd.read_pickle('dyn_v90all.pkl'); OPT=Dk['OPT']; DATA_END=pd.Timestamp(Dk['DATA_END'])
COLS=list(Dk['FEATURES'])+list(Dk['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions","product mix"] for f in OPT[b]]
FT=Dk['FT'].copy(); FT=FT[FT.acquired+pd.to_timedelta(FT.scoring_day,unit='D')<=DATA_END].reset_index(drop=True)
X=lambda d: prep(d,COLS).to_numpy()
co=pd.read_csv('ja5/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); co['d']=(co.decision_day-co.acquired).dt.days
GROUPS=[('July','final',lambda a:(a.month==7)),('August','final',lambda a:(a.month==8)),('September 1-12','final',lambda a:(a.month==9)&(a.day<=12)),
        ('September 13-30','early read',lambda a:(a.month==9)&(a.day>12)),('October','early read',lambda a:(a.month==10)),('November','early read',lambda a:(a.month==11))]
FT['g']=-1; co['g']=-1
for i,(n,s,f) in enumerate(GROUPS): FT.loc[f(FT.acquired.dt),'g']=i; co.loc[f(co.acquired.dt),'g']=i
FT=FT[FT.g>=0]; co=co[co.g>=0]; FT['p']=np.nan
jul=FT.g==0; fold=FT.user_id%4
for k in range(4):
    tr=jul&(fold!=k)&FT.label_final; te=jul&(fold==k)
    FT.loc[te,'p']=MODELS['gradient boosting']().fit(X(FT[tr]),FT.churn_next[tr]).predict_proba(X(FT[te]))[:,1]
full=MODELS['gradient boosting']().fit(X(FT[jul&FT.label_final]),FT.churn_next[jul&FT.label_final])
FT.loc[~jul,'p']=full.predict_proba(X(FT[~jul]))[:,1]
rng=np.random.default_rng(0); FT['tb']=rng.random(len(FT))
FT=FT.sort_values(['g','scoring_day','p','tb'],ascending=[True,True,False,False])
FT['rk']=FT.groupby(['g','scoring_day']).cumcount()+1; FT['pct']=(100*FT.rk/FT.groupby(['g','scoring_day']).rk.transform('size')).round(3)
W=FT.pivot_table(index='user_id',columns='scoring_day',values='pct',aggfunc='min')
D=pd.DataFrame({'g':co.g})
for s in W.columns: D[f'p{s}']=W[s].reindex(D.index)
D['ld']=co.d.where(co.d.between(0,90))
for c in [c for c in D.columns if c.startswith('p')]: D.loc[D.ld.notna()&(D.ld<int(c[1:])),c]=np.nan   # no call after the customer has asked
D=D.sample(frac=1,random_state=1)            # shuffle so row order says nothing about a customer
D.insert(0,'m',D.g.map({i:n for i,(n,_,_) in enumerate(GROUPS)})); D.insert(1,'f',D.g.map({i:int(s=='final') for i,(_,s,_) in enumerate(GROUPS)}))
rows=[{k:(None if pd.isna(v) else (v if k=='m' else int(v) if k in('g','f','ld') else float(v))) for k,v in r.items() if k!='g'} for r in D.to_dict('records')]
meta=[{"label":"build_months90.py","value":open(sys.argv[0]).read(),"type":"code","lang":"python"},
      {"label":"Groups","value":json.dumps([{"g":i,"name":n,"status":s} for i,(n,s,_) in enumerate(GROUPS)])},
      {"label":"Input","value":"churn_90d v1-90d feature table (July-November 2026 joiners, data to 17 Dec 2026), SMS return requests (cohort2.csv)"},
      {"label":"Model","value":"gradient boosting, 59 features; July out-of-fold over 4 customer folds; Aug-Nov scored by one model trained on all July joiners (frozen 21 Dec 2026)"}]
out=sys.argv[1] if len(sys.argv)>1 else 'imp/churn_months90.json'
json.dump({"rows":rows,"meta":meta},open(out,'w'),separators=(',',':'),allow_nan=False)
# reference numbers at 10% (rule: skip already called) for checking the page and for MLflow
print('rows',len(D)); 
for i,(n,s,_) in enumerate(GROUPS):
    d=D[D.g==i]; pc=d.filter(regex=r'^p\d'); fl=(pc<=10).any(axis=1); L=d.ld.notna()
    print(f"{n:16s} {s:10s} joined {len(d):6d} churned {int(L.sum()):5d} called {int(fl.sum()):5d} caught {int((fl&L).sum()):5d} prec {100*(fl&L).sum()/max(fl.sum(),1):.1f} rec {100*(fl&L).sum()/max(L.sum(),1):.1f}")
