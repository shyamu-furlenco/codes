"""Charts for the July + August joiners doc -> $JA_DATA/ja_c*.png"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OYA = os.path.join(HERE, "..", "one_year_activity")
sys.path.insert(0, OYA)
src = open(os.path.join(OYA, "charts.py")).read()
exec(src.split("# 1. where the 70,006 go")[0].replace('D = os.environ.get("OYA_DATA"', 'D_OYA = os.environ.get("OYA_DATA"')
     .replace('R = pd.read_pickle(D + "results.pkl")', "").replace('u = pd.read_pickle(D + "cohort.pkl")', ""))   # plt, COL, band(), alluvial()
from labels import BUCKET, JOURNEY_NAME
D = os.environ.get("JA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "ja")) + "/"
R = pd.read_pickle(D + "results_ja.pkl")
GN = {"stayer": "Stayers, paying", "unpaid": "Stayers, stopped paying", "churner": "Churners", "other": "Not in the comparison"}

# 1. joined -> group today
S = R["STATUS"].rename(index={"Jul": "Joined in July", "Aug": "Joined in August"}, columns=GN)
order = ["Stayers, paying", "Stayers, stopped paying", "Churners", "Not in the comparison"]
S = S.reindex(columns=order)
C = {"All July-August joiners": "#08519c", "Joined in July": "#3182bd", "Joined in August": "#6baed6", "Stayers, paying": "#1f77b4",
     "Stayers, stopped paying": "#bdbdbd", "Churners": "#404040", "Not in the comparison": "#e7e7e7"}
fig, ax = plt.subplots(figsize=(13, 5.8))
alluvial(ax, [{"All July-August joiners": int(S.values.sum())}, S.sum(axis=1).to_dict(), S.sum(axis=0).to_dict()],
         [pd.DataFrame([S.sum(axis=1).to_dict()], index=["All July-August joiners"]), S],
         ["All joiners", "Joining month", f"Where they are on {R['pop']['data_end']:%d %b %Y}"], C,
         f"{int(S.values.sum()):,} customers who joined in July or August 2026: where they are now")
plt.tight_layout(); plt.savefig(D + "ja_c1.png", dpi=110); plt.close()

# 2. when churners asked to return everything
cd = R["churn_days"]
fig, ax = plt.subplots(figsize=(11, 4.2))
bins = np.arange(0, 157, 7)
ax.hist(cd, bins=bins, color="#404040", edgecolor="white")
ax.axvline(91, color="#d62728", lw=1.5, ls="--")
ax.text(92, ax.get_ylim()[1] * 0.92, "about 3 months after joining\n(end of the minimum rental period)", color="#d62728", fontsize=9)
ax.set_xlabel("Days after joining when the churner placed the full-return request (each bar = 1 week)")
ax.set_ylabel("Churners")
ax.set_title(f"When the {len(cd):,} churners asked to return everything", loc="left", fontsize=12, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "ja_c2.png", dpi=110); plt.close()

# 3. month-since-joining movement
BC = R["BUCKET_COUNTS"].rename(index=BUCKET)
order = [BUCKET[k] for k in ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "no app data", "left"]]
COL2 = {BUCKET[k]: v for k, v in COL.items()}
cols = [{k: int(BC.at[k, m]) for k in order if BC.at[k, m] > 0} for m in BC.columns]
flows = [R["TRANS"][f"{a}->{b}"].rename(index=BUCKET, columns=BUCKET).reindex(index=order, columns=order, fill_value=0)
         for a, b in zip(BC.columns[:-1], BC.columns[1:])]
fig, ax = plt.subplots(figsize=(13, 7.5))
alluvial(ax, cols, flows, ["Month 1 after joining\n(days 0-29)", "Month 2\n(days 30-59)", "Month 3\n(days 60-89)"], COL2,
         "What joiners did in the app in each month after joining, and how they moved between groups", width=0.12)
plt.tight_layout(); plt.savefig(D + "ja_c3.png", dpi=110); plt.close()

# 4. churn next month by this month's group
LN = R["LEAVE_NEXT"].drop(index=["no app data"], errors="ignore")
LN = LN.sort_values(LN.columns[-1], ascending=False)
y = np.arange(len(LN))[::-1]
fig, ax = plt.subplots(figsize=(10.5, 4.6))
ax.barh(y + 0.2, LN.iloc[:, 0], height=0.4, color="#9ecae1", label="Month 1 group -> left by month 2")
ax.barh(y - 0.2, LN.iloc[:, 1], height=0.4, color="#08519c", label="Month 2 group -> left by month 3")
for yy, a, b in zip(y, LN.iloc[:, 0], LN.iloc[:, 1]):
    ax.text(a + 0.2, yy + 0.2, f"{a:.1f}%", va="center", fontsize=8)
    ax.text(b + 0.2, yy - 0.2, f"{b:.1f}%", va="center", fontsize=8)
ax.set_yticks(y, [BUCKET[k] for k in LN.index])
ax.set_xlabel("% of the group who had asked to return everything by the start of the next month")
ax.set_title("Who churns next, by what they did in the app this month", loc="left", fontsize=12, fontweight="bold")
ax.legend(frameon=False, fontsize=8, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "ja_c4.png", dpi=110); plt.close()

# 5. month-1 group -> churned eventually
M1 = R["M1_TO_GROUP"].drop(index=["no app data"], errors="ignore").sort_values("churner", ascending=False)
fig, ax = plt.subplots(figsize=(10.5, 4.2))
yy = np.arange(len(M1))[::-1]
ax.barh(yy, M1["churner"], color=[COL[k] for k in M1.index])
for i, (k, v) in enumerate(M1["churner"].items()):
    ax.text(v + 0.5, len(M1) - 1 - i, f"{v:.1f}% churned  (of {int(M1.at[k, 'customers']):,})", va="center", fontsize=9)
ax.set_yticks(yy, [BUCKET[k] for k in M1.index])
ax.set_xlim(0, M1["churner"].max() * 1.6)
ax.set_xlabel(f"% of the month-1 group who churned by {R['pop']['data_end']:%d %b}")
ax.set_title("Does the first month predict churn?", loc="left", fontsize=12, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "ja_c5.png", dpi=110); plt.close()

# 6. journeys
F = R["FUNNELS"]
JN = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fig, axes = plt.subplots(2, 4, figsize=(17, 8.5))
for ax, j in zip(axes.ravel(), JN):
    f = F[F["journey"] == j]
    y = np.arange(len(f))[::-1]
    w = f["customers"].to_numpy()
    ax.barh(y, w, left=(w.max() - w) / 2, color="#1f77b4", height=0.7)
    for y1, ww, lab, pc in zip(y, w, f["what"], f["% of step 1"]):
        ax.text(w.max() / 2, y1, f"{lab}\n{ww:,} customers ({pc:.0f}%)", ha="center", va="center", fontsize=8,
                color="white" if ww > w.max() * 0.45 else "black")
    ax.set_title(JOURNEY_NAME.get(j, j), loc="left", fontsize=11, fontweight="bold")
    ax.axis("off")
axes.ravel()[-1].axis("off")
axes.ravel()[-1].text(0, 0.5, "How to read: the top bar is every joiner (stayers\nand churners, with app data) who started the\n"
                      "journey; each bar below is how many got to that\nstep. % = share of those who started.", fontsize=10, va="center")
plt.suptitle("How far July-August joiners get in each app journey", x=0.01, ha="left", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(D + "ja_c6.png", dpi=110); plt.close()

# 7. behaviours: ONE chart, both groups on every row, sorted by the gap (stayers more at the top, churners more at the bottom)
TH = R["TH"].copy().sort_values("gap (stayers - churners, pp)")
y = np.arange(len(TH))
fig, ax = plt.subplots(figsize=(13, 10))
ax.barh(y + 0.2, TH["stayer %"], height=0.4, color="#1f77b4", label="Stayers (paying)")
ax.barh(y - 0.2, TH["churner %"], height=0.4, color="#404040", label="Churners")
for yy, a, b in zip(y, TH["stayer %"], TH["churner %"]):
    ax.text(a + 0.5, yy + 0.2, f"{a:.1f}%", va="center", fontsize=7.5, color="#1f77b4")
    ax.text(b + 0.5, yy - 0.2, f"{b:.1f}%", va="center", fontsize=7.5, color="#404040")
ax.set_yticks(y, TH.index, fontsize=9)
n_stay = int((TH["gap (stayers - churners, pp)"] > 0).sum())
ax.axhline(len(TH) - n_stay - 0.5, color="#999999", lw=0.8, ls="--")
ax.text(ax.get_xlim()[1] * 0.98 if False else 101, len(TH) - n_stay - 0.5, "", fontsize=8)
ax.set_xlim(0, 105)
ax.set_xlabel("% of the group who did it at least once, over the same days after joining")
ax.set_title("What stayers and churners did in the app over the same days after joining\n"
             "Top (above the dashed line): stayers did it more.  Bottom: churners did it more.", loc="left", fontsize=12, fontweight="bold")
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "ja_c7.png", dpi=110); plt.close()
print("ja charts written")
