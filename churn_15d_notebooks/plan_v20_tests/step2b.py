import sys, time, pickle; sys.path.insert(0,'imp'); from evalp import *; from feat2 import build
G=pickle.load(open('imp/step2_feats.pkl','rb')); R,O=pickle.load(open('imp/step2_res.pkl','rb')); TM=(7,8,9)
base=prep(FT,COLS)
noise={k:max(abs(summary(R[(g,m)])[k]-summary(R[('base',m)])[k]) for g in ['null 0','null 1','null 2'] for m in MODELS) for k in ['p5','p10','p20','pr_auc','cp10']}
cat=pd.read_csv('imp/x_cat.csv'); cnt=cat.pivot_table(index='user_id',columns='category',values='items',aggfunc='sum').fillna(0)
co=pd.read_csv('ja3/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); cc=((co.decision_day-co.acquired).dt.days<=45).astype(int)
def k2(train_users):
    tr=cnt.loc[cnt.index.intersection(train_users)]; yt=cc.reindex(tr.index).fillna(0); b=yt.mean()
    has=(tr>0); rate=(has.mul(yt,axis=0).sum()+100*b)/(has.sum()+100)
    w=cnt.reindex(np.unique(U)).fillna(0); tot=w.sum(axis=1).replace(0,np.nan); pres=w.gt(0)
    o=pd.DataFrame({'catw_mean':(w*rate).sum(axis=1)/tot,'catw_max':pres.mul(rate).where(pres).max(axis=1),'catw_min':pres.mul(rate).where(pres).min(axis=1)}).fillna(b)*100
    return o.reindex(U).to_numpy()
def run_k2(Xs,model):
    res=[]; inm=np.isin(MON,TM)
    for sch,fold in SCH.items():
        for f in range(4):
            te=jul&(fold==f); tr=inm&~te; X=np.hstack([Xs,k2(set(U[tr]))])
            p=MODELS[model]().fit(X[tr],Y[tr]).predict_proba(X[te])[:,1]; res.append(metrics(p,Y[te],U[te]))
    return res
def oot_k2(Xs,model):
    tr=np.isin(MON,(7,8)); te=MON==9; X=np.hstack([Xs,k2(set(U[tr]))]); p=MODELS[model]().fit(X[tr],Y[tr]).predict_proba(X[te])[:,1]; return metrics(p,Y[te],U[te])
mat=lambda dfs: pd.concat([base]+[prep(d,list(d.columns)) for d in dfs],axis=1).to_numpy()
G1,G2,G4=G['G1 product mix at joining'],G['G2 category item counts'],G['G4 order-system lifecycle events']
combos={'C1 product mix + category counts':('s',[G1,G2]),'C2 C1 + order-system events':('s',[G1,G2,G4]),'G3 category churn weights (fold-internal)':('k',[]),'C3 product mix + category churn weights':('k',[G1])}
rows=[]; t0=time.time()
for g,(kind,dfs) in combos.items():
    for m in MODELS:
        X=mat(dfs)
        r,o=(run(X,m,TM),oot(X,m,(7,8),9)) if kind=='s' else (run_k2(X,m),oot_k2(X,m))
        b,sb,sr=R[('base',m)],summary(R[('base',m)]),summary(r); w10=sum(x['p10']>y['p10'] for x,y in zip(r,b))
        ok=w10>=9 and sr['p10']-sb['p10']>2*noise['p10'] and sr['p5']-sb['p5']>-noise['p5'] and sr['p20']-sb['p20']>-noise['p20'] and o['p10']>=O[('base',m)]['p10']
        rows.append({'group':g,'model':m,'top10 better /12':w10,'top10 gain':round(sr['p10']-sb['p10'],3),'top5 gain':round(sr['p5']-sb['p5'],3),'top20 gain':round(sr['p20']-sb['p20'],3),
            'top1 gain':round(sr['p1']-sb['p1'],2),'top2 gain':round(sr['p2']-sb['p2'],2),'cust top10 gain':round(sr['cp10']-sb['cp10'],2),'PR-AUC gain':round(sr['pr_auc']-sb['pr_auc'],4),'OOT top10 gain':round(o['p10']-O[('base',m)]['p10'],3),'pass':ok,
            'new':fmt(sr)})
    print(g,f'{time.time()-t0:.0f}s',flush=True)
pd.set_option('display.width',350); pd.set_option('display.max_colwidth',200); T=pd.DataFrame(rows); print(T.drop(columns=['new']).to_string(index=False)); print(T[['group','model','new']].to_string(index=False)); T.to_csv('imp/step2b_table.csv',index=False)
