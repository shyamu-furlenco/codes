"""Step 3a: charts for the Google Doc (PNG, in $OYA_DATA)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
R = pd.read_pickle(D + "results.pkl")
u = pd.read_pickle(D + "cohort.pkl")
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})
COL = {"return flow": "#d62728", "problems & help": "#ff7f0e", "shop / swap / buy": "#2ca02c", "renew & pay only": "#1f77b4",
       "browse only": "#9edae5", "no app use": "#bdbdbd", "left": "#404040", "no app data": "#e7e7e7"}


def band(ax, x0, x1, y0a, y0b, y1a, y1b, color, alpha=0.35):
    """Curved band from [y0a, y0b] at x0 to [y1a, y1b] at x1."""
    t = np.linspace(0, 1, 50)
    s = 3 * t ** 2 - 2 * t ** 3
    xs = x0 + (x1 - x0) * t
    ax.fill_between(xs, y0a + (y1a - y0a) * s, y0b + (y1b - y0b) * s, color=color, alpha=alpha, lw=0)


def alluvial(ax, cols, flows, labels_col, colors, title, width=0.18, gap=0.012, total=None):
    """cols: list of {category: count}; flows: list of DataFrames (rows = categories of col i, cols = categories of col i+1)."""
    total = total or sum(cols[0].values())
    pos = []
    for i, c in enumerate(cols):
        y, p = 1.0, {}
        for k, v in c.items():
            h = v / total
            p[k] = [y - h, y]
            y -= h + gap
        pos.append(p)
        for k, (a, b) in p.items():
            ax.add_patch(plt.Rectangle((i - width / 2, a), width, b - a, color=colors.get(k, "#999"), lw=0))
            last = i == len(cols) - 1
            if b - a > 0.025 or (last and b - a > 0.003):
                lab = f"{k}\n{c[k]:,}" if b - a > 0.025 else f"{k}: {c[k]:,}"
                ax.text(i + width / 2 + 0.02 if last else i - width / 2 - 0.02, (a + b) / 2, lab,
                        ha="left" if last else "right", va="center", fontsize=8 if b - a > 0.025 else 7)
    for i, f in enumerate(flows):
        out_y = {k: pos[i][k][1] for k in pos[i]}
        in_y = {k: pos[i + 1][k][1] for k in pos[i + 1]}
        for a in f.index:
            for b in f.columns:
                v = f.at[a, b]
                if v <= 0 or a not in pos[i] or b not in pos[i + 1]:
                    continue
                h = v / total
                band(ax, i + width / 2, i + 1 - width / 2, out_y[a] - h, out_y[a], in_y[b] - h, in_y[b], colors.get(a, "#999"))
                out_y[a] -= h
                in_y[b] -= h
    ax.set_xlim(-0.9, len(cols) - 0.1)
    ax.set_ylim(min(min(v[0] for v in p.values()) for p in pos) - 0.02, 1.02)
    ax.set_xticks(range(len(cols)), labels_col, fontsize=10)
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")


# 1. where the 70,006 go: status on 1 Jul -> outcome on 1 Dec
OUT_ORDER = ["still renting, paying", "still renting, paying (returned some items)", "returned everything, then rented again",
             "return request pending", "still renting, unpaid 30+ days", "left: bought their items", "left: returned their items"]
OUT_COL = {"still renting, paying": "#1f77b4", "still renting, paying (returned some items)": "#6baed6",
           "returned everything, then rented again": "#9ecae1", "return request pending": "#fdae6b",
           "still renting, unpaid 30+ days": "#bdbdbd", "left: bought their items": "#74c476", "left: returned their items": "#404040",
           "current on 1 Jul": "#3182bd", "all items overdue on 1 Jul": "#969696", "active 1yr+ customers on 1 Jul": "#08519c"}
sx = R["STATUS_X_OUTCOME"].reindex(columns=OUT_ORDER, fill_value=0).reindex(["current on 1 Jul", "all items overdue on 1 Jul"])
c0 = {"active 1yr+ customers on 1 Jul": int(sx.values.sum())}
c1 = sx.sum(axis=1).to_dict()
c2 = sx.sum(axis=0).to_dict()
f0 = pd.DataFrame([c1], index=["active 1yr+ customers on 1 Jul"])
fig, ax = plt.subplots(figsize=(13, 6.2))
alluvial(ax, [c0, c1, c2], [f0, sx], ["1 Jul 2026", "status on 1 Jul", "where they are on 1 Dec 2026"], OUT_COL,
         "Where the 70,006 active 1-year+ customers went (1 Jul -> 1 Dec 2026)")
plt.tight_layout(); plt.savefig(D + "c1_outcomes.png", dpi=110); plt.close()

# 2. month-by-month movement between activity buckets
BC = R["BUCKET_COUNTS"]
order = ["return flow", "problems & help", "shop / swap / buy", "renew & pay only", "browse only", "no app use", "no app data", "left"]
cols = [{k: int(BC.at[k, m]) for k in order if BC.at[k, m] > 0} for m in BC.columns]
flows = [R["TRANS"][f"{a}->{b}"].reindex(index=order, columns=order, fill_value=0) for a, b in zip(BC.columns[:-1], BC.columns[1:])]
fig, ax = plt.subplots(figsize=(14, 8))
alluvial(ax, cols, flows, ["July", "August", "September", "October", "November"], COL,
         "How customers move between activity buckets each month (customer's main app activity that month)", width=0.14)
plt.tight_layout(); plt.savefig(D + "c2_movement.png", dpi=110); plt.close()

# 3. journey funnels (true step-by-step journeys only)
F = R["FUNNELS"]
J = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fig, axes = plt.subplots(2, 4, figsize=(17, 8.5))
for ax, j in zip(axes.ravel(), J):
    f = F[F["journey"] == j]
    y = np.arange(len(f))[::-1]
    w = f["customers"].to_numpy()
    ax.barh(y, w, left=(w.max() - w) / 2, color="#1f77b4", height=0.7)
    for yy, ww, lab, pc in zip(y, w, f["what"], f["% of step 1"]):
        ax.text(w.max() / 2, yy, f"{lab}\n{ww:,} ({pc:.0f}%)", ha="center", va="center", fontsize=8, color="white" if ww > w.max() * 0.45 else "black")
    ax.set_title(f"{j}", loc="left", fontsize=11, fontweight="bold")
    ax.axis("off")
axes.ravel()[-1].axis("off")
axes.ravel()[-1].text(0, 0.5, "Customers (of 68,145 with app data) who reached\neach step at least once, 1 Jul - 1 Dec 2026.\n"
                      "% = share of the journey's first step.", fontsize=10, va="center")
plt.suptitle("Journey funnels: how far customers go in each app journey", x=0.01, ha="left", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(D + "c3_funnels.png", dpi=110); plt.close()

# 4. leave rate next month by this month's bucket
LN = R["LEAVE_NEXT"].drop(index=["no app data"], errors="ignore")
avg = LN.mean(axis=1).sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.barh(range(len(avg))[::-1], avg.to_numpy(), color=[COL[k] for k in avg.index])
for i, (k, v) in enumerate(avg.items()):
    ax.text(v + 0.2, len(avg) - 1 - i, f"{v:.1f}%", va="center", fontsize=9)
ax.set_yticks(range(len(avg))[::-1], avg.index)
ax.set_xlabel("% who leave by the next month (average of Jul->Aug ... Oct->Nov)")
ax.set_title("Leaving next month, by what the customer did in the app this month", loc="left", fontsize=12, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "c4_leave_next.png", dpi=110); plt.close()

# 5. events that differ (stayers vs leavers, last 30 days and a month earlier), not circular
E = R["E"]
ok = (E["signal"] != "too rare") & ~E["circular for leavers"] & (E["family"] != "UNLMTD (other product)")
st = E[ok & (E["signal"] == "stayers more (also a month earlier)")].sort_values("stayer vs leaver (x)", ascending=False).head(12)
lv = E[ok & (E["signal"] == "leavers more (also a month earlier)")].sort_values("stayer vs leaver (x)").head(12)
fig, axes = plt.subplots(1, 2, figsize=(17, 6.5))
for ax, df, title in [(axes[0], st, "Stayers do more (also a month before)"), (axes[1], lv, "Leavers do more (already a month before leaving)")]:
    y = np.arange(len(df))[::-1]
    ax.barh(y + 0.2, df["stayer % (30 d)"], height=0.4, color="#1f77b4", label="stayers")
    ax.barh(y - 0.2, df["leaver % (30 d)"], height=0.4, color="#404040", label="leavers")
    for yy, a, b in zip(y, df["stayer % (30 d)"], df["leaver % (30 d)"]):
        ax.text(a, yy + 0.2, f" {a:.1f}%", va="center", fontsize=7, color="#1f77b4")
        ax.text(b, yy - 0.2, f" {b:.1f}%", va="center", fontsize=7, color="#404040")
    ax.set_yticks(y, [e[:45] for e in df.index], fontsize=8)
    ax.set_xlabel("% who did it in the 30 days before leaving / reference day")
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(D + "c5_events.png", dpi=110); plt.close()
print("charts written:", [f for f in os.listdir(D) if f.endswith(".png")])
