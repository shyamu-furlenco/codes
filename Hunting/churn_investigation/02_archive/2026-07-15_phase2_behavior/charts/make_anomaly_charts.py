"""Charts for ANOMALIES.md. Data from sql/11_anomaly_scan.sql (run 2026-07-14).
Window: pickup Jul-24 -> Jun-26, rnk=1, deduped (744,415 items; 718,138 returns).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from pathlib import Path

OUT = Path(__file__).parent

BLUE = "#2a78d6"
AQUA = "#1baf7a"
YELLOW = "#eda100"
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


def style_ax(ax):
    ax.tick_params(length=0)
    ax.grid(axis="x", visible=False)


# ---------------------------------------------------- C1: late-duration mix shift
# sql/11 query H. Pre = Oct-25..Feb-26 (5 mo), Post = Mar-26..Jun-26 (4 mo), returns.
H = {  # month: (items, late_1_2, late_3_4, late_5_7, late_8_14, late_15_30, late_gt30)
    "Oct-25": (32273, 3185, 2314, 1398, 749, 77, 7),
    "Nov-25": (33525, 3342, 2134, 1529, 561, 47, 6),
    "Dec-25": (35720, 3654, 2512, 1732, 603, 15, 16),
    "Jan-26": (35467, 3448, 2207, 1600, 699, 59, 27),
    "Feb-26": (36189, 3781, 2518, 2049, 973, 75, 27),
    "Mar-26": (37900, 3888, 3620, 3157, 1806, 200, 62),
    "Apr-26": (41825, 4083, 3054, 3273, 2693, 393, 16),
    "May-26": (45975, 4303, 3655, 3767, 2953, 827, 45),
    "Jun-26": (44005, 3984, 3315, 4200, 2901, 351, 44),
}
PRE = ["Oct-25", "Nov-25", "Dec-25", "Jan-26", "Feb-26"]
POST = ["Mar-26", "Apr-26", "May-26", "Jun-26"]
BUCKETS = ["1-2d", "3-4d", "5-7d", "8-14d", "15-30d", ">30d"]

pre_items = sum(H[m][0] for m in PRE)
post_items = sum(H[m][0] for m in POST)
pre_share = [100 * sum(H[m][k + 1] for m in PRE) / pre_items for k in range(6)]
post_share = [100 * sum(H[m][k + 1] for m in POST) / post_items for k in range(6)]
mult = [p / q for p, q in zip(post_share, pre_share)]

fig, ax = plt.subplots(figsize=(8.5, 4.4))
x = range(6)
bars = ax.bar(x, mult, 0.56, color=BLUE, zorder=3)
ax.axhline(1.0, color=BASE, lw=1.2, zorder=2)
for b, m in zip(bars, mult):
    ax.annotate(f"{m:.1f}x", (b.get_x() + b.get_width() / 2, b.get_height()),
                ha="center", va="bottom", fontsize=10, color=INK, fontweight="bold")
tick_labels = [f"{b}\n{ps:.2f}% -> {qs:.2f}%" for b, ps, qs in zip(BUCKETS, pre_share, post_share)]
ax.set_xticks(list(x), tick_labels, fontsize=9)
ax.set_xlabel("days picked up after the paid period ended")
ax.set_ylabel("share of monthly returns: post-break ÷ pre-break")
ax.set_ylim(0, 7.6)
ax.set_title("C1 — The Mar-26 break thickened the late tail, not just the count\n"
             "(Mar–Jun-26 share vs Oct-25–Feb-26 share; 1.0x = unchanged; under bars: pre -> post share)",
             fontsize=10.5, loc="left", color=INK, pad=12)
style_ax(ax)
fig.tight_layout()
fig.savefig(OUT / "a_c1_late_duration_shift.png", dpi=200)
plt.close(fig)

# ------------------------------------------- C2: contract window vs actual tenure
# sql/11 query B (returns): median span tenure_start->end vs median activation->pickup.
contracts = ["1-month\n(month-to-month)\nn=516k", "3-month\nn=57k", "6-month\nn=103k", "12-month\nn=41k"]
span = [30, 90, 181, 364]
tenure = [152, 285, 186, 368]

fig, ax = plt.subplots(figsize=(8.5, 4.4))
x = range(4)
w = 0.38
b1 = ax.bar([i - w / 2 for i in x], span, w, color=BLUE,
            label="contract window: tenure_end − tenure_start (median days)", zorder=3)
b2 = ax.bar([i + w / 2 for i in x], tenure, w, color=AQUA,
            label="actual time on rent: activation to pickup (median days)", zorder=3)
for bars in (b1, b2):
    for b in bars:
        ax.annotate(f"{b.get_height():.0f}", (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=9.5, color=INK)
ax.annotate("window = the rolling 30-day cycle,\nnot the rental relationship, so\n\"pickup near tenure_end\" is circular here",
            (0, 200), ha="center", fontsize=8.5, color=INK)
ax.set_xticks(list(x), contracts, fontsize=9)
ax.set_ylabel("days")
ax.set_ylim(0, 430)
ax.legend(frameon=False, loc="upper left", fontsize=8.5)
ax.set_title("C2 — Why the \"picked up near contract end\" stat is weak for the month-to-month majority",
             fontsize=10.5, loc="left", color=INK, pad=12)
style_ax(ax)
fig.tight_layout()
fig.savefig(OUT / "a_c2_contract_span_vs_tenure.png", dpi=200)
plt.close(fig)

# ------------------------------------- A1: late/on-time verdict flips by definition
# sql/11 query D2, returns: 718,138 total; 125,887 mismatch; 96,581 verdict flips.
total_r = 718138
flips = 96581
mismatch_same = 125887 - flips
agree = total_r - 125887
segs = [("both definitions agree", agree, BLUE),
        ("differ, same verdict", mismatch_same, AQUA),
        ("verdict flips (on-time/late)", flips, YELLOW)]

fig, ax = plt.subplots(figsize=(9, 2.6))
left = 0.0
for name, v, c in segs:
    share = 100 * v / total_r
    ax.barh(0, share, left=left, color=c, height=0.5, zorder=3,
            edgecolor=SURF, linewidth=2)
    label = f"{name}\n{v:,} ({share:.1f}%)"
    if share > 12:
        ax.annotate(label, (left + share / 2, 0), ha="center", va="center",
                    fontsize=9, color=SURF if c == BLUE else INK)
    else:
        ax.annotate(label, (left + share / 2, 0.42), ha="center", va="bottom",
                    fontsize=8.5, color=INK)
    left += share
ax.set_xlim(0, 100)
ax.set_ylim(-0.6, 1.0)
ax.set_yticks([])
ax.xaxis.set_major_formatter(mtick.PercentFormatter())
ax.grid(visible=False)
ax.tick_params(length=0)
ax.set_title("A1 — Does \"late pickup\" depend on the definition? (churned returns: pipeline post_ctd_pickup_days vs SMS charged_till_date_from_item)",
             fontsize=10, loc="left", color=INK, pad=10)
fig.tight_layout()
fig.savefig(OUT / "a_a1_definition_flips.png", dpi=200)
plt.close(fig)

# -------------------------------------------- A2: paid-days-left-at-pickup profile
# Bucketed post_ctd_pickup_days, all 744,415 deduped items.
a2 = [("<-180", 4036), ("-180..-91", 11906), ("-90..-31", 73362), ("-30..-8", 242365),
      ("-7..-1", 172831), ("0", 41606), ("+1..+7", 162007), ("+8..+30", 35288), (">+30", 1014)]
tot = sum(v for _, v in a2)
assert tot == 744415
shares = [100 * v / tot for _, v in a2]

fig, ax = plt.subplots(figsize=(9, 4.4))
x = range(9)
bars = ax.bar(x, shares, 0.62, color=BLUE, zorder=3)
for b, (name, v), s in zip(bars, a2, shares):
    ax.annotate(f"{s:.1f}%", (b.get_x() + b.get_width() / 2, b.get_height()),
                ha="center", va="bottom", fontsize=9, color=INK)
ax.axvline(5.5, color=BASE, lw=1.2, ls=(0, (4, 3)), zorder=2)
ax.annotate("picked up with paid days left: 67.8%", (5.28, 34.5), ha="right",
            fontsize=9, color=INK)
ax.annotate("after paid period: 26.6%", (5.75, 34.5), ha="left",
            fontsize=9, color=INK)
ax.set_xticks(list(x), [n for n, _ in a2], fontsize=9)
ax.set_xlabel("post_ctd_pickup_days at churn (negative = paid days forfeited)")
ax.set_ylabel("share of churned items")
ax.yaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_ylim(0, 38)
ax.set_title("A2 — Most churned items leave paid time on the table (median 5 paid days unused; 0.54% leave >180)",
             fontsize=10.5, loc="left", color=INK, pad=12)
style_ax(ax)
fig.tight_layout()
fig.savefig(OUT / "a_a2_paid_days_left.png", dpi=200)
plt.close(fig)

print("written:", sorted(p.name for p in OUT.glob("a_*.png")))
