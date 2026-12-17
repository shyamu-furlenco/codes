import sys, time, pickle, itertools; sys.path.insert(0,'imp'); from evalp import *
from sklearn.ensemble import HistGradientBoostingClassifier
G=pickle.load(open('imp/step2_feats.pkl','rb')); R,O=pickle.load(open('imp/step2_res.pkl','rb'))
X=pd.concat([prep(FT,COLS)]+[prep(G[k],list(G[k].columns)) for k in ['G1 product mix at joining','G2 category item counts','G4 order-system lifecycle events']],axis=1).to_numpy()
TM=(7,8,9); tr=np.isin(MON,(7,8)); te=MON==9; grid=[]
for leaves,msl,it,lr in itertools.product([15,31],[50,200,400],[300,600],[0.05,0.03]):
    mk=lambda leaves=leaves,msl=msl,it=it,lr=lr: HistGradientBoostingClassifier(max_iter=it,learning_rate=lr,max_leaf_nodes=leaves,min_samples_leaf=msl,l2_regularization=1.0,random_state=42)
    p=mk().fit(X[tr],Y[tr]).predict_proba(X[te])[:,1]; m=metrics(p,Y[te],U[te]); grid.append(((leaves,msl,it,lr),m['p10'],m['p5'],m['p20'],m['pr_auc']))
G_=pd.DataFrame(grid,columns=['setting','oot_p10','oot_p5','oot_p20','oot_pr']).sort_values('oot_p10',ascending=False); print(G_.head(8).to_string(index=False)); print('current setting (15,50,300,0.05):',G_[G_.setting==(15,50,300,0.05)].to_string(index=False))
best=G_.iloc[0].setting; print('best by OOT top-10%:',best)
leaves,msl,it,lr=best
MODELS['gb tuned']=lambda: HistGradientBoostingClassifier(max_iter=it,learning_rate=lr,max_leaf_nodes=leaves,min_samples_leaf=msl,l2_regularization=1.0,random_state=42)
cur=run(X,'gradient boosting',TM); tun=run(X,'gb tuned',TM)
print('July 12-fold  current GB:',fmt(summary(cur))); print('July 12-fold  tuned GB  :',fmt(summary(tun)),'| top10 better',sum(a['p10']>b['p10'] for a,b in zip(tun,cur)),'/12')
# rank average LR + GB
def run_blend(models):
    res=[]; inm=np.isin(MON,TM)
    for sch,fold in SCH.items():
        for f in range(4):
            tst=jul&(fold==f); trn=inm&~tst; ps=[pd.Series(MODELS[m]().fit(X[trn],Y[trn]).predict_proba(X[tst])[:,1]).rank(pct=True).to_numpy() for m in models]
            res.append(metrics(np.mean(ps,axis=0),Y[tst],U[tst]))
    return res
bl=run_blend(['logistic regression','gradient boosting']); print('July 12-fold  LR+GB rank average:',fmt(summary(bl)),'| top10 better than GB',sum(a['p10']>b['p10'] for a,b in zip(bl,cur)),'/12')
pickle.dump({'cur':cur,'tun':tun,'blend':bl,'best':best},open('imp/step3_res.pkl','wb'))
