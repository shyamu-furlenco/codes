"""Charts for the never-returned doc -> $OYA_DATA/nr_c*.png (results_nr.pkl + cohort + all-time return requests)."""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "charts.py")).read()
exec(src.split("# 1. where the 70,006 go")[0])                 # imports, D, R (results.pkl), u, COL, band(), alluvial()
from labels import BUCKET, JOURNEY_NAME
R = pd.read_pickle(D + "results_nr.pkl")
ra = pd.read_pickle(D + "returns_all.pkl")
u["never_requested"] = ~u["user_id"].isin(set(ra["user_id"]))
P = u[u["never_requested"] & (u["items_dec1"] > 0)].copy()
JUL = {"current on 1 Jul": "Paying on 1 Jul", "all items overdue on 1 Jul": "Not paying on 1 Jul"}
DEC = {"still renting, paying": "Still paying on 1 Dec", "still renting, unpaid 30+ days": "Stopped paying (30+ days) on 1 Dec"}
P["jul"], P["dec"] = P["status_jul1"].map(JUL), P["outcome_dec1"].map(DEC)
sx = pd.crosstab(P["jul"], P["dec"]).reindex(index=list(JUL.values()), columns=list(DEC.values()), fill_value=0)
pd.to_pickle(sx, D + "nr_status.pkl")

# 1. status flow
C = {"All never-returners": "#08519c", "Paying on 1 Jul": "#3182bd", "Not paying on 1 Jul": "#969696",
     "Still paying on 1 Dec": "#1f77b4", "Stopped paying (30+ days) on 1 Dec": "#bdbdbd"}
fig, ax = plt.subplots(figsize=(13, 5.5))
alluvial(ax, [{"All never-returners": int(sx.values.sum())}, sx.sum(axis=1).to_dict(), sx.sum(axis=0).to_dict()],
         [pd.DataFrame([sx.sum(axis=1).to_dict()], index=["All never-returners"]), sx],
         ["1 Jul 2026: everyone", "1 Jul 2026: paying or not", "1 Dec 2026: paying or not"], C,
         f"{int(sx.values.sum()):,} customers who never returned anything: paying on 1 July vs 1 December 2026")
plt.tight_layout(); plt.savefig(D + "nr_c1.png", dpi=110); plt.close()

# 2. month-by-month movement
BC = R["BUCKET_COUNTS"].drop(index=["left"]).rename(index=BUCKET)
order = [BUCKET[k] for k in ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "no app data"]]
COL2 = {BUCKET[k]: v for k, v in COL.items()}
cols = [{k: int(BC.at[k, m]) for k in order if BC.at[k, m] > 0} for m in BC.columns]
flows = [R["TRANS"][f"{a}->{b}"].rename(index=BUCKET, columns=BUCKET).reindex(index=order, columns=order, fill_value=0)
         for a, b in zip(BC.columns[:-1], BC.columns[1:])]
fig, ax = plt.subplots(figsize=(14, 7.5))
alluvial(ax, cols, flows, ["July", "August", "September", "October", "November"], COL2,
         "What never-returners did in the app each month, and how they moved between groups", width=0.14)
plt.tight_layout(); plt.savefig(D + "nr_c2.png", dpi=110); plt.close()

# 3. July group -> stopped paying by December
# only customers who were PAYING on 1 Jul (otherwise the result just repeats who was already behind in July)
Bj = R["B"]["2026-07"]
Pp = P[P["status_jul1"] == "current on 1 Jul"].set_index("user_id")
x = pd.DataFrame({"bucket": Bj.reindex(Pp.index), "stopped": Pp["outcome_dec1"] == "still renting, unpaid 30+ days"})
J = x.groupby("bucket")["stopped"].agg(customers="size", rate="mean")
J["still renting, unpaid 30+ days"] = (100 * J["rate"]).round(1)
J = J[J.index != "no app data"]
pd.to_pickle(J, D + "nr_july_stop.pkl")
stop = J["still renting, unpaid 30+ days"].sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.barh(range(len(stop))[::-1], stop.to_numpy(), color=[COL[k] for k in stop.index])
for i, (k, v) in enumerate(stop.items()):
    ax.text(v + 0.5, len(stop) - 1 - i, f"{v:.1f}% stopped paying by 1 Dec  (of {int(J.at[k, 'customers']):,})", va="center", fontsize=9)
ax.set_yticks(range(len(stop))[::-1], [BUCKET[k] for k in stop.index])
ax.set_xlim(0, stop.max() * 1.9)
ax.set_xlabel("% who had stopped paying (30+ days) by 1 December (only customers who were paying on 1 July)")
ax.set_title("Never-returners paying in July: what they did in the app in July vs stopping payment later", loc="left", fontsize=12, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "nr_c3.png", dpi=110); plt.close()

# 4. journeys
F = R["FUNNELS"]
JN = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fig, axes = plt.subplots(2, 4, figsize=(17, 8.5))
for ax, j in zip(axes.ravel(), JN):
    f = F[F["journey"] == j]
    y = np.arange(len(f))[::-1]
    w = f["customers"].to_numpy()
    if w.max() == 0:
        ax.axis("off"); continue
    ax.barh(y, w, left=(w.max() - w) / 2, color="#1f77b4", height=0.7)
    for yy, ww, lab, pc in zip(y, w, f["what"], f["% of step 1"]):
        ax.text(w.max() / 2, yy, f"{lab}\n{ww:,} customers ({pc:.0f}%)", ha="center", va="center", fontsize=8,
                color="white" if ww > w.max() * 0.45 else "black")
    ax.set_title(JOURNEY_NAME.get(j, j), loc="left", fontsize=11, fontweight="bold")
    ax.axis("off")
axes.ravel()[-1].axis("off")
axes.ravel()[-1].text(0, 0.5, "How to read: the top bar is every never-returner\nwho started the journey; each bar below is how\n"
                      "many got to that step. % = share of those who\nstarted. Period: 1 Jul - 1 Dec 2026.", fontsize=10, va="center")
plt.suptitle("How far never-returners get in each app journey", x=0.01, ha="left", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(D + "nr_c4.png", dpi=110); plt.close()

# 5. behaviours: never-returners (paying) vs leavers, split by which group does it more
TH = R["TH"].copy()
TH["nr_more"] = TH["stayer %"] > TH["leaver %"]
fig, axes = plt.subplots(1, 2, figsize=(17, 7.5), gridspec_kw={"width_ratios": [1, 1.4]})
for ax, flag, title in [(axes[0], True, "Things never-returners do more"), (axes[1], False, "Things leavers do more")]:
    t = TH[TH["nr_more"] == flag].sort_values("leaver %" if not flag else "stayer %")
    y = np.arange(len(t))
    ax.barh(y + 0.2, t["stayer %"], height=0.4, color="#1f77b4", label="Never returned (paying), last 30 days")
    ax.barh(y - 0.2, t["leaver %"], height=0.4, color="#404040", label="Leavers, last 30 days before leaving")
    ax.scatter(t["stayer % month earlier"], y + 0.2, marker="|", s=160, color="#08306b", zorder=3, label="Never returned, a month earlier")
    ax.scatter(t["leaver % month earlier"], y - 0.2, marker="|", s=160, color="#d62728", zorder=3, label="Leavers, a month earlier")
    for yy, a, b in zip(y, t["stayer %"], t["leaver %"]):
        ax.text(a, yy + 0.2, f" {a:.1f}%", va="center", fontsize=7, color="#1f77b4")
        ax.text(b, yy - 0.2, f" {b:.1f}%", va="center", fontsize=7, color="#404040")
    ax.set_yticks(y, t["theme"], fontsize=9)
    ax.set_xlim(0, max(t["stayer %"].max(), t["leaver %"].max()) * 1.2)
    ax.set_xlabel("% of the group who did it")
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "nr_c5.png", dpi=110); plt.close()
print("nr charts written; status table:\n", sx)
