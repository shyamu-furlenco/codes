"""Candidate features for Step 2, as of each scoring day S (only what happened before S; app events also exported before S)."""
import numpy as np, pandas as pd
APP=["Washing Machine","Refrigerator","Livpure Water Purifier","Drink Prime","TV","Microwave","Air Conditioner","Water Purifier"]
def build(FT):
    keys=FT[['user_id','scoring_day']].rename(columns={'scoring_day':'S'}); idx=pd.MultiIndex.from_frame(keys); out={}
    cat=pd.read_csv('imp/x_cat.csv'); cat=cat[cat.user_id.isin(FT.user_id.unique())]
    g=cat.assign(app=cat.category.isin(APP)*cat['items'],mb=cat.category.isin(['Mattress','Bed'])*cat['items']).groupby('user_id').agg(mix_appliance_items=('app','sum'),mix_mattress_bed_items=('mb','sum'),mix_categories=('category','nunique'))
    g['mix_furniture_only']=(g.mix_appliance_items==0).astype(int)
    P1=g.reindex(FT.user_id).fillna(0).reset_index(drop=True); out['G1 product mix at joining']=P1
    cnt=cat.pivot_table(index='user_id',columns='category',values='items',aggfunc='sum').fillna(0)
    keep=[c for c in cnt.columns if (cnt[c]>0).sum()>=300]; cnt['other']=cnt.drop(columns=keep).sum(axis=1); cnt=cnt[keep+['other']]
    K1=pd.DataFrame(cnt.reindex(FT.user_id).fillna(0).to_numpy(),columns=['cat_'+c.lower().replace(' ','_') for c in cnt.columns]); out['G2 category item counts']=K1
    def fam(df,fams,day='day_n',avail=None):
        x=df.merge(keys.drop_duplicates(),on='user_id'); m=x[day]<x.S
        if avail: m&=x[avail]<x.S
        x=x[m]; cols={}
        for f,names in fams.items():
            xf=x[x.iloc[:,1].isin(names)]
            cols[f'{f}_events']=xf.groupby(['user_id','S']).n.sum().reindex(idx).fillna(0).to_numpy()
            cols[f'{f}_days_since_last']=(xf.S-xf[day]).groupby([xf.user_id,xf.S]).min().reindex(idx).fillna(999).to_numpy()
        return pd.DataFrame(cols)
    sm=pd.read_csv('imp/x_sms.csv'); sm=sm[(sm.day_n>=0)&sm.user_id.isin(FT.user_id.unique())][['user_id','name','day_n','n']]
    out['G4 order-system lifecycle events']=fam(sm,{'sms_settlement':['SETTLEMENT_INITIATED'],'sms_overdue':['RENEWAL_OVERDUE'],'sms_payfail':['RENEWAL_PAYMENT_FAILED','RENEWAL_PAYMENT_ATTEMPT_FAILED','RENEWAL_PAYMENT_RETRY_WINDOW_EXPIRED'],
        'sms_autopay':['PRODUCTS_AUTOPAY_UPDATED_EVENT'],'sms_renewal_paid':['RENEWAL_PAYMENT_COMPLETED','RENEWAL_ORDERED','RENEWAL_APPLIED'],'sms_penalty':['PENALTY_CREATED','PENALTY_OVERDUE'],'sms_up_for_renewal':['RENTAL_PRODUCT_UP_FOR_RENEWAL']})
    mv=pd.read_csv('imp/x_mev.csv'); mv=mv[mv.user_id.isin(FT.user_id.unique())][['user_id','event','day_n','avail_n','n']]
    out['G5 address/map and autopay-cancel screens']=fam(mv,{'app_address':['Address Selection Page Opened','Map Page Opened','Map Page Loaded'],
        'app_acm':['ACM Screen Loaded','ACM end mandate heads up screen','ACM end mandate cta clicked','ACM heads up screen cta cancel autopay clicked','ACM end mandate retention bottom sheet cta clicked']},avail='avail_n')
    out['G6 commitment (add-ons, payment, renewal success, review)']=fam(mv,{'app_vas':['VAS Edit Page Opened','VAS FOMO page Opened'],'app_payment':['Payment Initiated','Payment Page Loaded'],
        'app_renewal_success':['Renewal Success Page Opened With Attribute'],'app_review':['App Review Collection Attempted']},avail='avail_n')
    return out, cnt
