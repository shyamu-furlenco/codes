import sys, pickle; sys.path.insert(0,'imp'); from evalp import *
G=pickle.load(open('imp/step2_feats.pkl','rb'))
X=pd.concat([prep(FT,COLS)]+[prep(G[k],list(G[k].columns)) for k in ['G1 product mix at joining','G2 category item counts','G4 order-system lifecycle events']],axis=1).to_numpy()
inm=np.isin(MON,(7,8,9)); p=np.full(len(FT),np.nan)
for f in range(4):                                    # one out-of-fold score per July row (train: Jul-Sep minus the July test fold)
    te=jul&(U%4==f); tr=inm&~te; p[te]=MODELS['gradient boosting']().fit(X[tr],Y[tr]).predict_proba(X[te])[:,1]
J=FT[jul][['user_id','scoring_day','churn_next']].copy(); J['p']=p[jul]
co=pd.read_csv('ja3/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); J['d']=J.user_id.map((co.decision_day-co.acquired).dt.days)
def evaluate(sel):
    A=J[sel]; leaver=A.d.le(45)&A.d.ge(A.scoring_day)
    cust=A.groupby('user_id').apply(lambda g:(g.d.le(45)&g.d.ge(g.scoring_day)).any())
    return dict(calls=len(A),customers_called=A.user_id.nunique(),week_precision=round(100*A.churn_next.mean(),2),
                customer_precision=round(100*cust.mean(),2),leavers_reached=int(cust.sum()),calls_per_leaver=round(len(A)/max(cust.sum(),1),1))
def flat(share):
    k=J.groupby('scoring_day').p.rank(ascending=False,method='first'); n=J.groupby('scoring_day').p.transform('size'); return (k<=share*n).to_numpy()
def global_cut(share): return (J.p.rank(ascending=False,method='first')<=round(share*len(J))).to_numpy()
def cooldown(sel_fn,share,cool):
    order=J.sort_values('scoring_day'); called={}; keep=np.zeros(len(J),bool); budget=round(share*len(J)); pos={i:k for k,i in enumerate(J.index)}
    # same total calls: per scoring day, the global-cut count for that day, skipping customers called in the last `cool` days
    per_day=pd.Series(sel_fn(share)).groupby(J.scoring_day.to_numpy()).sum()
    for S,g in J.groupby('scoring_day'):
        g=g[[called.get(u,-999)<=S-cool for u in g.user_id]].nlargest(int(per_day.get(S,0)),'p')
        for i,u in zip(g.index,g.user_id): keep[pos[i]]=True; called[u]=S
    return keep
rows=[]
for share in (0.01,0.02,0.05,0.10,0.20):
    rows.append({'share':f'{int(share*100)}%','plan':'flat share every scoring day',**evaluate(flat(share))})
    rows.append({'share':f'{int(share*100)}%','plan':'one cut across all days (precision-first)',**evaluate(global_cut(share))})
    rows.append({'share':f'{int(share*100)}%','plan':'one cut + no repeat call within 14 days',**evaluate(cooldown(global_cut,share,14))})
pd.set_option('display.width',250); T=pd.DataFrame(rows); print(T.to_string(index=False)); T.to_csv('imp/step4_table.csv',index=False)
print('calls by scoring day at 10%, one cut:',pd.Series(global_cut(0.10)).groupby(J.scoring_day.to_numpy()).sum().to_dict())
J.to_pickle('imp/step4_scores.pkl')
