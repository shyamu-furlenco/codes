"""Charts for the clearer Doc (v2): same data as charts.py, plain-language labels, theme chart instead of raw events. -> $OYA_DATA/v2_*.png"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "charts.py")).read()
exec(src.split("# 1. where the 70,006 go")[0])                 # imports, D, R, u, COL, band(), alluvial()
from labels import OUTCOME, OUTCOME_ORDER, JUL, BUCKET, JOURNEY_NAME

# 1. where they went
OCOL = {"Still renting, paying": "#1f77b4", "Still renting, paying (returned a few items)": "#6baed6", "Left, then came back": "#9ecae1",
        "Asked to return, pickup pending": "#fdae6b", "Has items, stopped paying (30+ days)": "#bdbdbd", "Left: bought the items": "#74c476",
        "Left: returned the items": "#404040", "Paying on 1 Jul": "#3182bd", "Not paying on 1 Jul": "#969696", "All 1-year+ customers": "#08519c"}
sx = R["STATUS_X_OUTCOME"].rename(index=JUL, columns=OUTCOME).reindex(index=["Paying on 1 Jul", "Not paying on 1 Jul"], columns=OUTCOME_ORDER, fill_value=0)
c0 = {"All 1-year+ customers": int(sx.values.sum())}
fig, ax = plt.subplots(figsize=(13, 6.2))
alluvial(ax, [c0, sx.sum(axis=1).to_dict(), sx.sum(axis=0).to_dict()],
         [pd.DataFrame([sx.sum(axis=1).to_dict()], index=["All 1-year+ customers"]), sx],
         ["1 Jul 2026: everyone", "1 Jul 2026: paying or not", "1 Dec 2026: where they are now"], OCOL,
         "Where 70,006 customers (with us 1+ year) went between 1 July and 1 December 2026")
plt.tight_layout(); plt.savefig(D + "v2_c1.png", dpi=110); plt.close()

# 2. month by month
BC = R["BUCKET_COUNTS"].rename(index=BUCKET)
order = [BUCKET[k] for k in ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "no app data", "left"]]
COL2 = {BUCKET[k]: v for k, v in COL.items()}
cols = [{k: int(BC.at[k, m]) for k in order if BC.at[k, m] > 0} for m in BC.columns]
flows = [R["TRANS"][f"{a}->{b}"].rename(index=BUCKET, columns=BUCKET).reindex(index=order, columns=order, fill_value=0)
         for a, b in zip(BC.columns[:-1], BC.columns[1:])]
fig, ax = plt.subplots(figsize=(14, 8))
alluvial(ax, cols, flows, ["July", "August", "September", "October", "November"], COL2,
         "What customers did in the app each month, and how they moved between groups", width=0.14)
plt.tight_layout(); plt.savefig(D + "v2_c2.png", dpi=110); plt.close()

# 3. journeys
F = R["FUNNELS"]
J = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fig, axes = plt.subplots(2, 4, figsize=(17, 8.5))
for ax, j in zip(axes.ravel(), J):
    f = F[F["journey"] == j]
    y = np.arange(len(f))[::-1]
    w = f["customers"].to_numpy()
    ax.barh(y, w, left=(w.max() - w) / 2, color="#1f77b4", height=0.7)
    for yy, ww, lab, pc in zip(y, w, f["what"], f["% of step 1"]):
        ax.text(w.max() / 2, yy, f"{lab}\n{ww:,} customers ({pc:.0f}%)", ha="center", va="center", fontsize=8,
                color="white" if ww > w.max() * 0.45 else "black")
    ax.set_title(JOURNEY_NAME.get(j, j), loc="left", fontsize=11, fontweight="bold")
    ax.axis("off")
axes.ravel()[-1].axis("off")
axes.ravel()[-1].text(0, 0.5, "How to read: the top bar is everyone who started\nthe journey; each bar below is how many got to\n"
                      "that step. % = share of those who started.\nPeriod: 1 Jul - 1 Dec 2026.", fontsize=10, va="center")
plt.suptitle("How far customers get in each app journey", x=0.01, ha="left", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(D + "v2_c3.png", dpi=110); plt.close()

# 4. leaving next month
LN = R["LEAVE_NEXT"].drop(index=["no app data"], errors="ignore")
avg = LN.mean(axis=1).sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.barh(range(len(avg))[::-1], avg.to_numpy(), color=[COL[k] for k in avg.index])
for i, (k, v) in enumerate(avg.items()):
    ax.text(v + 0.2, len(avg) - 1 - i, f"{v:.1f}% leave next month", va="center", fontsize=9)
ax.set_yticks(range(len(avg))[::-1], [BUCKET[k] for k in avg.index])
ax.set_xlim(0, avg.max() * 1.45)
ax.set_xlabel("% of the group who leave by the next month (average over Jul-Nov)")
ax.set_title("Who leaves next month, by what they did in the app this month", loc="left", fontsize=12, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "v2_c4.png", dpi=110); plt.close()

# 5. themes: stayers vs leavers, last month (bars) and a month earlier (dots)
TH = R["TH"]
fig, axes = plt.subplots(1, 2, figsize=(17, 7.5))
for ax, side, title in [(axes[0], "stay", "Things stayers do more"), (axes[1], "leave", "Things leavers do more")]:
    t = TH[TH["side"] == side]
    t = t.sort_values("leaver %" if side == "leave" else "stayer %")
    y = np.arange(len(t))
    ax.barh(y + 0.2, t["stayer %"], height=0.4, color="#1f77b4", label="Stayers, last 30 days")
    ax.barh(y - 0.2, t["leaver %"], height=0.4, color="#404040", label="Leavers, last 30 days before leaving")
    ax.scatter(t["stayer % month earlier"], y + 0.2, marker="|", s=160, color="#08306b", zorder=3, label="Stayers, a month earlier")
    ax.scatter(t["leaver % month earlier"], y - 0.2, marker="|", s=160, color="#d62728", zorder=3, label="Leavers, a month earlier")
    for yy, a, b in zip(y, t["stayer %"], t["leaver %"]):
        ax.text(a, yy + 0.2, f" {a:.1f}%", va="center", fontsize=7, color="#1f77b4")
        ax.text(b, yy - 0.2, f" {b:.1f}%", va="center", fontsize=7, color="#404040")
    ax.set_yticks(y, t["theme"], fontsize=9)
    ax.set_xlabel("% of the group who did it")
    ax.set_xlim(0, max(t["stayer %"].max(), t["leaver %"].max()) * 1.15)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "v2_c5.png", dpi=110); plt.close()
print("v2 charts written")
