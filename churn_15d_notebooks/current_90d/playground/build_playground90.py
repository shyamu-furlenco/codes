"""Churn playground data, 90-day definition: one row per July 2026 joiner scored by churn_90d v1-90d (with user_id, added 18-Dec at the user's request).
pct_dXX = rank of the customer's out-of-fold score among the customers active on checkpoint XX (15, 30, 45, 60, 75), as a percentage
(lower = riskier). Flagged at call share s = any checkpoint pct <= s, the same rule as the EARLY CATCH tables in churn_90d_model.
Leaver = asked to return everything within 90 days of joining. Rows end at the request, so a flag is always before asking."""
import json, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
nb=json.load(open('out90/churn_90d_model.ipynb'))
exec(next("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" and "#  MODEL HELPERS" in "".join(c["source"])))
Dk=pd.read_pickle('dyn_v90.pkl'); OPT=Dk['OPT']
COLS=list(Dk['FEATURES'])+list(Dk['DEPTH'])+[f for b in ["service requests","days since joining","checkout facts","upsell orders","app behaviour","account actions","product mix"] for f in OPT[b]]
FT=Dk['FT']; FT=FT[FT.label_final].reset_index(drop=True)
X=prep(FT,COLS).to_numpy(); y=FT.churn_next.to_numpy(); fold=(FT.user_id%4).to_numpy(); p=np.zeros(len(FT))
for f in range(4):
    t=fold==f; p[t]=MODELS['gradient boosting']().fit(X[~t],y[~t]).predict_proba(X[t])[:,1]
FT['p']=p; FT['pct']=100*FT.groupby('scoring_day')['p'].rank(ascending=False,method='first')/FT.groupby('scoring_day')['p'].transform('size')
W=FT.pivot_table(index='user_id',columns='scoring_day',values='pct',aggfunc='min')
co=pd.read_csv('ja3/cohort2.csv',parse_dates=['acquired','decision_day']).set_index('user_id'); co['d']=(co.decision_day-co.acquired).dt.days
co=co[co.acquired.dt.month==7]; u=FT.drop_duplicates('user_id').set_index('user_id')
D=pd.DataFrame(index=co.index)
for s in W.columns: D[f'pct_d{s}']=W[s].reindex(D.index).round(3)
D['scored']=D.index.isin(W.index).astype(int)
d=co.d; D['leaver']=d.between(0,90).astype(int); D['leave_day']=d.where(D.leaver==1)
D['later']=np.select([D.leaver==1,d>90],['Left by day 90','Left after day 90'],'Still renting')
src=u[['src_ios','src_android','src_mweb','src_web']].reindex(D.index).fillna(0)
D['platform']=np.select([src.src_ios==1,src.src_android==1,src.src_mweb==1,src.src_web==1],['iOS app','Android app','Mobile web','Website'],'Unknown')
pu=pd.read_csv('ja2/profile_users.csv').set_index('user_id'); city=pu.city.reindex(D.index)
top=city.value_counts().head(8).index; D['city']=city.where(city.isin(top),'Other cities').fillna('Other cities')
cat=pd.read_csv('ja2/join_categories.csv'); cat=cat[cat.user_id.isin(D.index)]
APP=["Washing Machine","Refrigerator","Livpure Water Purifier","Drink Prime","TV","Microwave","Air Conditioner","Water Purifier"]
has_app=set(cat[cat.category.isin(APP)].user_id); mb_only=set(cat.user_id)-set(cat[~cat.category.isin(['Mattress','Bed'])].user_id)
D['basket']=np.select([D.index.isin(mb_only),D.index.isin(has_app)],['Mattress or bed only','Has an appliance'],'Other furniture')
it=u.join_items.reindex(D.index); D['items']=pd.cut(it,[-1,1,2,4,1e9],labels=['1 item','2 items','3-4 items','5+ items']).astype(str).replace('nan','Unknown')
ds=u.join_discount_share.reindex(D.index); D['discount']=pd.cut(ds,[-1,0.1,0.3,10],labels=['Under 10%','10-30%','Over 30%']).astype(str).replace('nan','Unknown')
D['join_date']=pd.cut(co.acquired.dt.day,[0,10,20,31],labels=['1-10 July','11-20 July','21-31 July']).astype(str)
pay=pd.read_csv('imp/pay.csv').drop_duplicates('user_id').set_index('user_id'); rent=pay.rent_sum.reindex(D.index)
D['rent']=pd.cut(rent,[-1,600,1000,1500,1e9],labels=['Under Rs 600','Rs 600-1,000','Rs 1,000-1,500','Over Rs 1,500']).astype(str).replace('nan','Unknown')
c2=pd.read_pickle('bucket45_c2.pkl'); b=c2.bucket.reindex(D.index).fillna('').str[:2]
RM={'1.':'Moving to another city','2.':'Moving within the city','3.':'No longer needed','4.':'Cost','5.':'Product did not work out','6a':'No reason (product/service issue)','6b':'No reason (delivery issue)','6c':'No reason (payment trouble)','6d':'No reason (nothing on record)'}
D['reason']=np.where(D.leaver==1,b.map(RM).fillna('Not matched'),'')
RET=['Return Products Screen Opened','Return Products Proceed Clicked','Return Reason Selected','Returns PSMT Pop Up Displayed','Returns PSMT Pop Up Clicked']
e=pd.read_csv('ja3/ev_export.csv',usecols=['user_id','event','day']); e=e[e.event.isin(RET)&e.user_id.isin(D.index[D.leaver==1])]
e['day_n']=(pd.to_datetime(e.day)-co.acquired.reindex(e.user_id).to_numpy()).dt.days
e['ahead']=e.user_id.map(D.leave_day)-e.day_n; first=e[(e.ahead>=1)&(e.day_n>=0)].groupby('user_id').ahead.max().reindex(D.index)
D['warn_day']=(D.leave_day-first).where(D.leaver==1)
D['warning']=np.where(D.leaver==1,np.select([first>=30,first>=7,first>=1],['30+ days ahead','7-29 days ahead','1-6 days ahead'],'No warning in the app'),'')
D=D.rename_axis('user_id').reset_index(); D.insert(0,'customer',np.arange(1,len(D)+1))   # user_id added 18-Dec at the user's request (to identify and test)
rows=json.loads(D.to_json(orient='records'))
meta=[{"label":"build_playground90.py","value":open(sys.argv[0]).read(),"type":"code","lang":"python"},
      {"label":"Input","value":"churn_90d v1-90d feature table (July 2026 joiners, data to 1 Dec 2026), SMS return requests, MoEngage events, checkout orders, plutus categories, return reasons"},
      {"label":"Model","value":"churn_90d_model v1-90d, gradient boosting, 59 features, out-of-fold over 4 customer folds; checkpoints 15, 30, 45, 60, 75; label = asks to return between the checkpoint and day 90"}]
json.dump({"rows":rows,"meta":meta},open(sys.argv[1] if len(sys.argv)>1 else 'imp/churn_playground90.json','w'),separators=(',',':'))
L=D.leaver==1; pc=D.filter(like='pct_d')
print(len(D),'customers |',int(D.scored.sum()),'scored |',int(L.sum()),'leavers |',D.later.value_counts().to_dict(),'| warning',D.warning[L].value_counts().to_dict())
for s in (1,2,5,10,20):
    fl=(pc<=s).any(axis=1); print(f'share {s}%: customers flagged {fl.sum()}, caught {(fl&L).sum()} ({100*(fl&L).sum()/L.sum():.2f}%), precision {100*(fl&L).sum()/fl.sum():.2f}%')
