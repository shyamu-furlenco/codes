import json, numpy as np, pandas as pd, warnings, time; warnings.filterwarnings("ignore")
from sklearn.metrics import average_precision_score, roc_auc_score
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
D=pd.read_pickle('dyn_v90.pkl'); FT=D['FT']; FT=FT[FT.label_final].reset_index(drop=True); OPT=D['OPT']
base=list(D['FEATURES'])+list(D['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions"] for f in OPT[b]]
mix=list(OPT['product mix']); sms=list(OPT['order system events'])
Y=FT.churn_next.to_numpy(); U=FT.user_id.to_numpy(); S=FT.scoring_day.to_numpy()
ju=np.unique(U); SCH={'uid':U%4}
for seed in (11,22):
    m_=dict(zip(ju,np.random.default_rng(seed).integers(0,4,len(ju)))); SCH[seed]=np.array([m_[x] for x in U])
def metrics(p,y,u,s):
    o={'pr_auc':average_precision_score(y,p),'roc':roc_auc_score(y,p)}
    r=pd.Series(p).groupby(s).rank(ascending=False,method='first').to_numpy(); n=pd.Series(s).map(pd.Series(s).value_counts()).to_numpy()
    order=np.argsort(-p); rank=np.empty(len(p)); rank[order]=np.arange(len(p)); ch=set(u[y==1])
    for k in (0.01,0.02,0.05,0.10,0.20):
        t=int(100*k); sel=rank<round(k*len(p)); o[f'p{t}']=100*y[sel].mean()
        fl=r<=k*n; fc=set(u[fl]); cc=set(u[fl&(y==1)])
        o[f'cp{t}']=100*len(cc)/len(fc); o[f'cr{t}']=100*len(cc)/len(ch); o[f'd30_{t}']=100*len(set(u[fl&(y==1)&(s<=30)]))/len(ch)
    return o
def run(cols,model,perm=None):
    X=FT[cols].to_numpy(float)
    if perm is not None: X=X.copy(); idx=[cols.index(c) for c in perm[1]]; X[:,idx]=X[perm[0]][:,idx]
    res=[]
    for sch,fold in SCH.items():
        for f in range(4):
            te=fold==f; p=MODELS[model]().fit(X[~te],Y[~te]).predict_proba(X[te])[:,1]; res.append(metrics(p,Y[te],U[te],S[te]))
    return res
KEYS=['p10','cp10','d30_10','pr_auc']
out=[]; t0=time.time()
for model in ['logistic regression','gradient boosting']:
    b=run(base,model); bm=pd.DataFrame(b).mean()
    out.append({'group':'v19 features','model':model,**bm.round(3).to_dict()})
    noise=[]
    for g in range(3):
        rng=np.random.default_rng(100+g); r_=run(base+mix+sms,model,(rng.permutation(len(FT)),mix+sms)); noise.append(pd.DataFrame(r_).mean()-bm)
    nz=pd.DataFrame(noise).abs().max()
    for name,cols in [('+ product mix',base+mix),('+ order-system events',base+sms),('+ both (v20 set)',base+mix+sms)]:
        r=run(cols,model); df=pd.DataFrame(r); dm=df.mean()
        row={'group':name,'model':model,**dm.round(3).to_dict()}
        for k_ in KEYS:
            row[f'{k_} folds better/12']=int((df[k_].to_numpy()>pd.DataFrame(b)[k_].to_numpy()).sum()); row[f'{k_} gain']=round(dm[k_]-bm[k_],3); row[f'{k_} noise']=round(nz[k_],3)
        row['pass']=all(row[f'{k_} folds better/12']>=9 and row[f'{k_} gain']>2*row[f'{k_} noise'] for k_ in ['p10','pr_auc'])
        out.append(row); print(name,model,f'{time.time()-t0:.0f}s',flush=True)
T=pd.DataFrame(out); T.to_csv('imp/t90_table.csv',index=False)
pd.set_option('display.width',400); pd.set_option('display.max_columns',60)
print(T[['group','model','p1','p2','p5','p10','p20','cp10','cr10','d30_10','pr_auc','roc']+[c for c in T.columns if 'folds' in c or 'gain' in c]+['pass']].to_string(index=False))
