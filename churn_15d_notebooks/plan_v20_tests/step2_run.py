import sys, time, pickle; sys.path.insert(0,'imp'); from evalp import *
G=pickle.load(open('imp/step2_feats.pkl','rb')); TM=(7,8,9)
base=prep(FT,COLS); rng=np.random.default_rng(7)
for r in range(3):
    G[f'null {r}']=pd.DataFrame(rng.poisson(0.3,(len(FT),10)),columns=[f'noise{r}_{j}' for j in range(10)])
R={}; O={}; t0=time.time()
def mat(extra=None): return (base if extra is None else pd.concat([base,prep(extra,list(extra.columns))],axis=1)).to_numpy()
for m in MODELS:
    Xb=mat(); R[('base',m)]=run(Xb,m,TM); O[('base',m)]=oot(Xb,m,(7,8),9)
for g,df in G.items():
    X=mat(df)
    for m in MODELS: R[(g,m)]=run(X,m,TM); O[(g,m)]=oot(X,m,(7,8),9)
    print(g,f'{time.time()-t0:.0f}s',flush=True)
pickle.dump((R,O),open('imp/step2_res.pkl','wb'))
noise={k:max(abs(summary(R[(g,m)])[k]-summary(R[('base',m)])[k]) for g in G if g.startswith('null') for m in MODELS) for k in ['p5','p10','p20','pr_auc','cp10']}
print('noise',{k:round(v,4) for k,v in noise.items()})
rows=[]
for g in G:
    for m in MODELS:
        b,r=R[('base',m)],R[(g,m)]; sb,sr=summary(b),summary(r)
        w10=sum(x['p10']>y['p10'] for x,y in zip(r,b))
        ok=(w10>=9 and sr['p10']-sb['p10']>2*noise['p10'] and sr['p5']-sb['p5']>-noise['p5'] and sr['p20']-sb['p20']>-noise['p20'] and O[(g,m)]['p10']>=O[('base',m)]['p10'])
        rows.append({'group':g,'model':m,'top10 better /12':w10,'top10 gain':round(sr['p10']-sb['p10'],3),'top5 gain':round(sr['p5']-sb['p5'],3),'top20 gain':round(sr['p20']-sb['p20'],3),
                     'top1 gain':round(sr['p1']-sb['p1'],2),'top2 gain':round(sr['p2']-sb['p2'],2),'cust top10 gain':round(sr['cp10']-sb['cp10'],2),'PR-AUC gain':round(sr['pr_auc']-sb['pr_auc'],4),
                     'OOT top10 gain':round(O[(g,m)]['p10']-O[('base',m)]['p10'],3),'pass':ok})
pd.set_option('display.width',320); T=pd.DataFrame(rows); print(T.to_string(index=False)); T.to_csv('imp/step2_table.csv',index=False)
print({m:fmt(summary(R[('base',m)])) for m in MODELS})
