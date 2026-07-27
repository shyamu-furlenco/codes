"""Generate charts for the rental churn behavior report.

Data pasted verbatim from Databricks query results (see ../sql/ for queries).
Window: pickup_date >= 2024-07-01 AND < 2026-07-01, rnk = 1, deduped by item_ids.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from pathlib import Path

OUT = Path(__file__).parent

# palette (dataviz reference, light mode, validated)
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


# ---------------------------------------------------------------- chart 1
# sql/02_tenure_buckets.sql — items per bucket, summed over churn_flag
buckets = ["0-30d", "31-90d", "91-180d", "181-365d", "365d+"]
ret_items = [10021 + 6746, 83723 + 34275, 143145 + 67341, 166043 + 69419, 95393 + 42023]
tto_items = [95 + 185, 683 + 991, 2460 + 2998, 4521 + 4298, 5520 + 4526]
assert sum(ret_items) == 718129 and sum(tto_items) == 26277  # excl. 9 unknown-activation rows

ret_pct = [100 * v / sum(ret_items) for v in ret_items]
tto_pct = [100 * v / sum(tto_items) for v in tto_items]

fig, ax = plt.subplots(figsize=(8, 4.2))
x = range(len(buckets))
w = 0.38
b1 = ax.bar([i - w / 2 for i in x], ret_pct, w, color=BLUE, label="Returns (n=718k)", zorder=3)
b2 = ax.bar([i + w / 2 for i in x], tto_pct, w, color=AQUA, label="TTO buyouts (n=26k)", zorder=3)
for bars in (b1, b2):
    for b in bars:
        ax.annotate(f"{b.get_height():.0f}%", (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=9, color=INK)
ax.set_xticks(list(x), buckets)
ax.set_ylabel("share of churned items")
ax.yaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_ylim(0, 45)
ax.set_title("Time to churn (activation to pickup) — returns exit at ~6 months, buyouts at ~10+",
             fontsize=11, loc="left", color=INK, pad=12)
ax.legend(frameon=False, loc="upper left", fontsize=9)
style_ax(ax)
fig.tight_layout()
fig.savefig(OUT / "01_time_to_churn_distribution.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------- chart 2
# sql/03_monthly_trend.sql — per month: (tto_full, tto_full_rev, tto_part, tto_part_rev,
#                                        ret_full, ret_full_rev, ret_part, ret_part_rev)
M = [
    ("Jul-24", 457, 304015, 454, 260358, 12843, 7380070, 5030, 2706251),
    ("Aug-24", 401, 271430, 444, 256857, 12982, 7438294, 5436, 2982505),
    ("Sep-24", 441, 274247, 396, 225391, 12963, 7431980, 5089, 2732308),
    ("Oct-24", 385, 206716, 300, 161886, 13284, 7569632, 6753, 3642036),
    ("Nov-24", 484, 298248, 363, 189290, 11988, 6737790, 5920, 3138144),
    ("Dec-24", 595, 346215, 406, 237891, 14620, 7739585, 6124, 3212417),
    ("Jan-25", 462, 256273, 561, 288125, 16456, 8715267, 7402, 3720315),
    ("Feb-25", 407, 263895, 461, 240713, 16297, 8579019, 6908, 3457450),
    ("Mar-25", 499, 316963, 480, 257858, 19459, 10039791, 8363, 4112020),
    ("Apr-25", 466, 295696, 475, 247476, 19393, 9975151, 8555, 4252778),
    ("May-25", 591, 337775, 515, 279147, 21359, 10735779, 8841, 4341298),
    ("Jun-25", 558, 352821, 585, 295842, 21343, 10808003, 8954, 4463984),
    ("Jul-25", 582, 340044, 602, 317149, 23557, 11989193, 10380, 5195674),
    ("Aug-25", 449, 261704, 579, 296053, 21753, 11295101, 9980, 5023733),
    ("Sep-25", 468, 270189, 477, 251538, 22910, 11779911, 10317, 5285393),
    ("Oct-25", 528, 322817, 481, 260227, 22065, 11352920, 10208, 5291356),
    ("Nov-25", 531, 298949, 559, 282133, 23456, 12006665, 10069, 5146276),
    ("Dec-25", 702, 382065, 542, 278576, 25008, 12788990, 10712, 5484845),
    ("Jan-26", 644, 341641, 639, 354531, 24519, 12654591, 10948, 5515375),
    ("Feb-26", 777, 414443, 715, 373223, 24668, 12702513, 11521, 5837459),
    ("Mar-26", 749, 423661, 695, 343352, 26216, 13534625, 11684, 5948452),
    ("Apr-26", 695, 397254, 622, 310655, 28964, 14864052, 12861, 6533190),
    ("May-26", 674, 391560, 835, 441336, 31602, 15965148, 14373, 7124306),
    ("Jun-26", 734, 422826, 812, 446550, 30624, 15842815, 13381, 6634287),
]
months = [m[0] for m in M]
full_items = [m[1] + m[5] for m in M]
part_items = [m[3] + m[7] for m in M]
rev_lakh = [(m[2] + m[4] + m[6] + m[8]) / 1e5 for m in M]
assert sum(full_items) + sum(part_items) == 744415  # cross-foot vs health check

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.4), sharex=True,
                               gridspec_kw={"hspace": 0.32})
xi = range(len(months))
ax1.plot(xi, full_items, color=BLUE, lw=2, marker="o", ms=3.5, label="FULL churn items")
ax1.plot(xi, part_items, color=AQUA, lw=2, marker="o", ms=3.5, label="PARTIAL churn items")
ax1.annotate(f"{full_items[-1]:,}", (xi[-1], full_items[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.annotate(f"{part_items[-1]:,}", (xi[-1], part_items[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax1.set_ylabel("items churned / month")
ax1.set_ylim(0, 36000)
ax1.legend(frameon=False, loc="upper left", fontsize=9)
ax1.set_title("Monthly churn volume roughly doubled in 24 months; FULL:PARTIAL mix stable at ~69:31",
              fontsize=11, loc="left", color=INK, pad=10)
style_ax(ax1)

ax2.plot(xi, rev_lakh, color=BLUE, lw=2, marker="o", ms=3.5)
ax2.annotate(f"₹{rev_lakh[-1]:.0f}L", (xi[-1], rev_lakh[-1]), xytext=(6, 2),
             textcoords="offset points", fontsize=9, color=INK)
ax2.set_ylabel("monthly revenue lost (₹ lakh)")
ax2.set_ylim(0, 260)
ax2.set_title("Monthly recurring revenue attached to churned items (₹ lakh)",
              fontsize=11, loc="left", color=INK, pad=10)
ax2.set_xticks(list(xi)[::2], months[::2], rotation=45, ha="right")
style_ax(ax2)
fig.tight_layout()
fig.savefig(OUT / "02_monthly_trend.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------- chart 3
# sql/04_full_vs_partial.sql
panels = [
    ("Churned items", [511608, 232807], "{:,.0f}"),
    ("Customers affected", [189084, 67995], "{:,.0f}"),
    ("Median tenure (days)", [185, 183], "{:.0f}"),
    ("Picked up after paid period", [25.5, 29.2], "{:.1f}%"),
]
fig, axes = plt.subplots(1, 4, figsize=(10.5, 3.4))
for ax, (title, vals, fmt) in zip(axes, panels):
    bars = ax.bar([0, 1], vals, 0.62, color=[BLUE, AQUA], zorder=3)
    for b, v in zip(bars, vals):
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks([0, 1], ["FULL", "PARTIAL"])
    ax.set_title(title, fontsize=10, color=INK, pad=10)
    ax.set_ylim(0, max(vals) * 1.22)
    ax.set_yticks([])
    ax.grid(visible=False)
    ax.tick_params(length=0)
fig.suptitle("FULL vs PARTIAL churn — same timing, different scale", fontsize=11,
             color=INK, x=0.02, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(OUT / "03_full_vs_partial.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------- chart 4
# sql/06_late_pickup_by_churn_month.sql — returns only
late_share = [28.56, 26.58, 26.06, 29.66, 27.98, 28.98, 25.07, 23.56, 25.07, 28.56,
              30.51, 28.38, 26.22, 22.54, 22.15, 23.95, 22.73, 23.89, 22.67, 26.04,
              33.60, 32.31, 33.82, 33.62]
assert len(late_share) == 24

fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(xi, late_share, color=BLUE, lw=2, marker="o", ms=3.5)
i_mar = months.index("Mar-26")
ax.scatter([i_mar], [late_share[i_mar]], s=52, color=BLUE, zorder=4,
           edgecolors=SURF, linewidths=2)
ax.annotate("Mar-26: 33.6%\nstep change", (i_mar, late_share[i_mar]),
            xytext=(-72, 14), textcoords="offset points", fontsize=9, color=INK)
ax.set_ylabel("returned items picked up late (%)")
ax.set_ylim(0, 40)
ax.yaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_xticks(list(xi)[::2], months[::2], rotation=45, ha="right")
ax.set_title("Share of returns picked up after the paid period ended — stable ~22–30%, then a Mar-26 break to ~33%",
             fontsize=11, loc="left", color=INK, pad=12)
style_ax(ax)
fig.tight_layout()
fig.savefig(OUT / "04_late_pickup_share.png", dpi=200)
plt.close(fig)

print("charts written:", sorted(p.name for p in OUT.glob("*.png")))
