import sys, time, pickle; sys.path.insert(0,'imp'); from evalp import *; from feat2 import build
G,cnt=build(FT); pickle.dump(G,open('imp/step2_feats.pkl','wb'))
for k,v in G.items(): print(k, v.shape, 'nonzero share', round(float((v.replace(999,0)!=0).any(axis=1).mean()),3))
X=prep(FT,COLS).to_numpy(); t=time.time(); MODELS['gradient boosting']().fit(X[np.isin(MON,(7,8,9))],Y[np.isin(MON,(7,8,9))]); print('one GB fit',round(time.time()-t,1),'s')
