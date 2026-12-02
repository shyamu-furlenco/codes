import re, pickle, pandas as pd, numpy as np
exec(open("t2.py").read().replace('pickle.dump', '#'))
k = G["k"]; CWF = pd.concat([G["CW"], G["window_flags"](G["CW"], G["EV"], G["M"])], axis=1)
print(k[k.group.isin(["long-stayer","year-1 churner"])].groupby(["group", k.acquired.dt.to_period("Q")]).size().unstack(0).to_string())
CWF["jm"] = CWF["acquired"].dt.to_period("M")
A = list(G["ACTIVITIES"].index)
L = CWF[CWF.group=="long-stayer"]; C = CWF[CWF.group=="year-1 churner"]
wL = L.groupby(["window","jm"],observed=True).size()/L.groupby("window",observed=True).size()
wC = C.groupby(["window","jm"],observed=True).size()/C.groupby("window",observed=True).size()
C = C.assign(w=(wL/wC).reindex(pd.MultiIndex.from_frame(C[["window","jm"]])).fillna(0).to_numpy())
std = {a: np.nansum(C[a]*C.w)/C.w[C[a].notna()].sum() for a in A}
out = pd.DataFrame({"L": L[A].mean()*100, "C raw": C[A].mean()*100, "C same join months": pd.Series(std)*100}).round(1)
print(out.to_string())
# upsell timing among churners: day of first upsell vs decision day
EV=G["EV"]; up = EV[EV.activity=="ordered more items (upsell)"].merge(k[["user_id","group","decision_day_n"]], on="user_id")
c = up[up.group=="year-1 churner"]; gap = (c.decision_day_n - c.day_n)
print("churner upsells: days before decision quantiles", gap.quantile([.1,.25,.5,.75,.9]).to_dict(), "share within 30d before decision", (gap.between(0,30)).mean().round(3))
