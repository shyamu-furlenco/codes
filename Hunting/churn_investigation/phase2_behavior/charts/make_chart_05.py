"""Chart 05: weekly-bin time-to-churn histogram (returns) showing the renewal-boundary comb.
Data from sql/10_why_six_months.sql (query A), run 2026-07-14."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path(__file__).parent
BLUE = "#2a78d6"
INK = "#0b0b0b"
MUTED = "#898781"
GRID = "#e1e0d9"
BASE = "#c3c2b7"
SURF = "#fcfcfb"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "text.color": INK, "axes.edgecolor": BASE, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": SURF, "axes.facecolor": SURF,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
})

# returns per 7-day tenure bin, weeks 0-59
returns = [2330, 3452, 3521, 4451, 7275, 6981, 6429, 8048, 10214, 14103, 13521, 17718,
           36722, 38927, 14505, 10900, 16380, 25826, 12787, 8889, 11116, 19099, 13511,
           8965, 11226, 23073, 30915, 12129, 8393, 10457, 16405, 8746, 5765, 6600, 10947,
           8357, 5042, 5457, 8706, 10734, 5614, 5032, 6412, 9821, 6198, 4788, 5993, 8087,
           6204, 4321, 4889, 9375, 14251, 5956, 3574, 4028, 5869, 3416, 2370, 2244]
days = [w * 7 + 3.5 for w in range(60)]

fig, ax = plt.subplots(figsize=(10, 4.6))
ax.bar(days, returns, width=6.1, color=BLUE, zorder=3)
for month, label in [(3, "month 3\n75.6k (97% month-to-month)"),
                     (6, "month 6\n54.0k (57% 6-mo contract expiry)"),
                     (12, "month 12\n23.6k (37% 12-mo contracts + TTO peak)")]:
    d = month * 30.44
    ax.annotate(label, (d, {3: 39500, 6: 32000, 12: 15000}[month]),
                ha="center", va="bottom", fontsize=8.5, color=INK)
ax.set_xticks([m * 30.44 for m in range(0, 14)],
              [f"m{m}" if m else "0" for m in range(0, 14)])
ax.set_xlabel("tenure at churn (months since activation)")
ax.set_ylabel("returned items per 7-day bin")
ax.set_ylim(0, 46000)
ax.set_xlim(-5, 420)
ax.tick_params(length=0)
ax.grid(axis="x", visible=False)
ax.set_title("Churn lands on renewal boundaries — a comb of monthly spikes, not a smooth curve (returns, Jul-24 to Jun-26)",
             fontsize=11, loc="left", color=INK, pad=12)
fig.tight_layout()
fig.savefig(OUT / "05_tenure_comb.png", dpi=200)
print("written 05_tenure_comb.png")
