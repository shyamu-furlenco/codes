"""Generate charts 06 (customer-grain acquisition vs churn) and 07 (item-grain flow)
for the acquisition-vs-churn section of the report.

Data pasted verbatim from Databricks query results (see ../sql/12-14). Window:
churn = pickups Jul-2024..Jun-2026 (rnk = 1, deduped by item_ids);
acquisition = activation months Jul-2024..Jun-2026 on delivered_revenue_base_query.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from pathlib import Path

OUT = Path(__file__).parent

# palette (dataviz reference, light mode, validated) — same as make_charts.py
BLUE = "#2a78d6"
AQUA = "#1baf7a"
INK = "#0b0b0b"
MUTED = "#898781"
GRID = "#e1e0d9"
BASE = "#c3c2b7"
SURF = "#fcfcfb"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "text.color": INK,
    "axes.edgecolor": BASE,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "figure.facecolor": SURF,
    "axes.facecolor": SURF,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
})


def style_ax(ax):
    ax.tick_params(length=0)
    ax.grid(axis="x", visible=False)


months = ["Jul-24", "Aug-24", "Sep-24", "Oct-24", "Nov-24", "Dec-24",
          "Jan-25", "Feb-25", "Mar-25", "Apr-25", "May-25", "Jun-25",
          "Jul-25", "Aug-25", "Sep-25", "Oct-25", "Nov-25", "Dec-25",
          "Jan-26", "Feb-26", "Mar-26", "Apr-26", "May-26", "Jun-26"]

# sql/13 — COUNT(DISTINCT fur_id) WHERE activation_date = acquisition_date, by activation month
new_cust = [9007, 9345, 9463, 8763, 9487, 11487, 11696, 10838, 11683, 13290, 13235, 13732,
            15973, 15153, 13268, 10418, 13420, 13746, 13423, 12805, 13843, 15170, 17529, 18292]
# sql/14 — COUNT(DISTINCT user_ids) WHERE churn_flag = 'FULL', by pickup month
full_cust = [5790, 5780, 5479, 6041, 5579, 6314, 6801, 6646, 7884, 7878, 8444, 8853,
             9581, 8677, 9034, 9048, 9351, 9806, 9806, 9774, 10523, 11411, 12598, 12358]
# sql/13 — COUNT(DISTINCT accountable_entity_id) WHERE type = 'ITEM', by activation month
del_items = [29575, 31187, 31930, 32527, 36524, 43728, 44583, 40329, 39507, 45900, 48601, 51695,
             57559, 56787, 49242, 41336, 50621, 52662, 49308, 47074, 49089, 51872, 58167, 63502]
# sql/14 — deduped churned items by pickup month
churn_items = [18784, 19263, 18889, 20722, 18755, 21745, 24881, 24073, 28801, 28889, 31306, 31440,
               35121, 32761, 34172, 33282, 34615, 36964, 36750, 37681, 39344, 43142, 47484, 45551]

assert sum(churn_items) == 744415   # cross-foot vs churn health check
assert sum(del_items) == 1103305    # cross-foot vs window-distinct delivered items

net_cust = [a - b for a, b in zip(new_cust, full_cust)]
ratio_cust = [100 * b / a for a, b in zip(new_cust, full_cust)]
ratio_items = [100 * b / a for a, b in zip(del_items, churn_items)]
net_items = [a - b for a, b in zip(del_items, churn_items)]
xi = range(len(months))

# ---------------------------------------------------------------- chart 6
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(9, 9.2), sharex=True,
                                    gridspec_kw={"hspace": 0.42})

ax1.plot(xi, new_cust, color=BLUE, lw=2, marker="o", ms=3.5, label="New customers acquired")
ax1.plot(xi, full_cust, color=AQUA, lw=2, marker="o", ms=3.5, label="Customers fully churned")
ax1.annotate(f"{new_cust[-1]:,}", (xi[-1], new_cust[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.annotate(f"{full_cust[-1]:,}", (xi[-1], full_cust[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.set_ylabel("customers / month")
ax1.set_ylim(0, 20000)
ax1.legend(frameon=False, loc="upper left", fontsize=9)
ax1.set_title("Acquisition vs full churn — both grew, churn grew faster (+48.8% vs +30.4%, Jul24-Jun25 vs Jul25-Jun26)",
              fontsize=11, loc="left", color=INK, pad=10)
style_ax(ax1)

bars = ax2.bar(xi, net_cust, 0.7, color=BLUE, zorder=3)
i_pk, i_tr = net_cust.index(max(net_cust)), net_cust.index(min(net_cust))
for i, txt_dy in ((i_pk, 4), (i_tr, 4)):
    ax2.annotate(f"{months[i]}\n{net_cust[i]:+,}", (i, net_cust[i]), xytext=(0, txt_dy),
                 textcoords="offset points", ha="center", va="bottom", fontsize=9, color=INK)
ax2.set_ylabel("net customer adds / month")
ax2.set_ylim(0, 7800)
ax2.set_title("Net customer adds (acquisitions − full churns) — always positive, but no higher than two years ago",
              fontsize=11, loc="left", color=INK, pad=10)
style_ax(ax2)

ax3.plot(xi, ratio_cust, color=BLUE, lw=2, marker="o", ms=3.5,
         label="Customers fully churned per 100 acquired")
ax3.plot(xi, ratio_items, color=AQUA, lw=2, marker="o", ms=3.5,
         label="Items churned per 100 delivered")
i_oct = months.index("Oct-25")
ax3.scatter([i_oct], [ratio_cust[i_oct]], s=52, color=BLUE, zorder=4,
            edgecolors=SURF, linewidths=2)
ax3.annotate(f"Oct-25: {ratio_cust[i_oct]:.0f}\n(acquisition dip)", (i_oct, ratio_cust[i_oct]),
             xytext=(-14, 10), textcoords="offset points", ha="right", fontsize=9, color=INK)
ax3.annotate(f"{ratio_cust[-1]:.0f}", (xi[-1], ratio_cust[-1]), xytext=(6, -9),
             textcoords="offset points", fontsize=9, color=INK)
ax3.annotate(f"{ratio_items[-1]:.0f}", (xi[-1], ratio_items[-1]), xytext=(6, 3),
             textcoords="offset points", fontsize=9, color=INK)
ax3.set_ylabel("exits per 100 adds")
ax3.set_ylim(0, 100)
ax3.legend(frameon=False, loc="lower right", fontsize=9)
ax3.set_title("Replacement load — exits per 100 same-month adds drifted from ~60 to ~73",
              fontsize=11, loc="left", color=INK, pad=10)
ax3.set_xticks(list(xi)[::2], months[::2], rotation=45, ha="right")
style_ax(ax3)

fig.tight_layout()
fig.savefig(OUT / "06_acquisition_vs_churn.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------- chart 7
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.4), sharex=True,
                               gridspec_kw={"hspace": 0.32})

ax1.plot(xi, del_items, color=BLUE, lw=2, marker="o", ms=3.5, label="Items delivered")
ax1.plot(xi, churn_items, color=AQUA, lw=2, marker="o", ms=3.5, label="Items churned")
ax1.annotate(f"{del_items[-1]:,}", (xi[-1], del_items[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.annotate(f"{churn_items[-1]:,}", (xi[-1], churn_items[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.set_ylabel("items / month")
ax1.set_ylim(0, 70000)
ax1.legend(frameon=False, loc="upper left", fontsize=9)
ax1.set_title("Items in vs items out — deliveries +31.7%, churn +58.9% (Jul24-Jun25 vs Jul25-Jun26)",
              fontsize=11, loc="left", color=INK, pad=10)
style_ax(ax1)

ax2.bar(xi, net_items, 0.7, color=BLUE, zorder=3)
year1 = sum(net_items[0:12]) / 12
year2 = sum(net_items[12:24]) / 12
ax2.plot([-0.35, 11.35], [year1, year1], color=INK, lw=1.2, ls="--", zorder=4)
ax2.plot([11.65, 23.35], [year2, year2], color=INK, lw=1.2, ls="--", zorder=4)
ax2.annotate(f"Jul24-Jun25 avg {year1:,.0f}/mo", (5.5, year1), xytext=(0, 6),
             textcoords="offset points", ha="center", fontsize=9, color=INK)
ax2.annotate(f"Jul25-Jun26 avg {year2:,.0f}/mo", (17.5, year2), xytext=(0, 6),
             textcoords="offset points", ha="center", fontsize=9, color=INK)
ax2.set_ylabel("net item adds / month")
ax2.set_ylim(0, 27000)
ax2.set_title("Net item adds (delivered − churned) — fleet still grows, ~10% slower than a year ago",
              fontsize=11, loc="left", color=INK, pad=10)
ax2.set_xticks(list(xi)[::2], months[::2], rotation=45, ha="right")
style_ax(ax2)

fig.tight_layout()
fig.savefig(OUT / "07_items_in_vs_out.png", dpi=200)
plt.close(fig)

print("charts written:", sorted(p.name for p in OUT.glob("0[67]_*.png")))
