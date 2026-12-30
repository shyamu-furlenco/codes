import sys, pickle; sys.path.insert(0,'imp'); from evalp import *
G=pickle.load(open('imp/step2_feats.pkl','rb'))
X=pd.concat([prep(FT,COLS)]+[prep(G[k],list(G[k].columns)) for k in ['G1 product mix at joining','G2 category item counts','G4 order-system lifecycle events']],axis=1).to_numpy()
co=pd.read_csv('ja3/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); d=pd.Series(U).map((co.decision_day-co.acquired).dt.days).to_numpy()
YC=((d>=FT.scoring_day.to_numpy())&(d<=45)).astype(int)            # target C: asks to return any time from the scoring day up to day 45
leaver_row=YC                                                        # same yardstick for both models: this customer leaves by day 45, flagged before asking
inm=np.isin(MON,(7,8,9)); out={}
for name,yy in [('7-day window (now)',Y),('up to day 45',YC)]:
    res=[]
    for sch,fold in SCH.items():
        for f in range(4):
            te=jul&(fold==f); tr=inm&~te; p=MODELS['gradient boosting']().fit(X[tr],yy[tr]).predict_proba(X[te])[:,1]
            order=np.lexsort((np.random.default_rng(42).random(len(p)),-p)); rank=np.empty(len(p)); rank[order]=np.arange(len(p)); r={}
            cl=pd.Series(leaver_row[te]).groupby(U[te]).max()
            for k in (0.01,0.02,0.05,0.10,0.20):
                sel=rank<round(k*len(p)); fc=pd.Series(sel).groupby(U[te]).max(); t=int(100*k)
                r[f'cust_p{t}']=100*(fc&cl).sum()/fc.sum(); r[f'calls_reaching_p{t}']=100*leaver_row[te][sel].mean(); r[f'cust_r{t}']=100*(fc&cl).sum()/cl.sum()
            res.append(r)
    out[name]=res; s=summary(res); print(name,' '.join(f'{k}={v:.2f}' for k,v in s.items()))
a,b=out['up to day 45'],out['7-day window (now)']; print('up-to-45 better on customer precision at 10%:',sum(x['cust_p10']>y['cust_p10'] for x,y in zip(a,b)),'/12; at 20%:',sum(x['cust_p20']>y['cust_p20'] for x,y in zip(a,b)),'/12')
