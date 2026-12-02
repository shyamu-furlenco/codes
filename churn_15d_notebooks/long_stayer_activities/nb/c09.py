# =============================================================================
#  CHARTS: long-stayers vs the comparison group (run parts A and B first)
#    1. first year (part A): % in a typical 60-day window, long-stayers vs year-1 churners who were still with us
#    2. recent (part B): % in the 90 days before the reference day, long-stayers vs long-tenure leavers
#    3. app (part B): % using each app family in the 30 days before the reference day (decision period for leavers)
#    4. app check: the same, days 31-60 before (a month earlier): the groups look alike there
# =============================================================================
import matplotlib.pyplot as plt

GREY, BLUE, ORANGE = "#9aa0a6", "#1f77b4", "#ff7f0e"


def pair_bars(ax, df, a, b, title, la, lb):
    df = df[[a, b]].dropna().sort_values(a)
    y = np.arange(len(df))
    ax.barh(y + 0.2, df[a], height=0.4, color=BLUE, label=la)
    ax.barh(y - 0.2, df[b], height=0.4, color=ORANGE, label=lb)
    ax.set_yticks(y, df.index, fontsize=8)
    ax.set_xlabel("% of customers")
    ax.set_title(title, fontsize=10, loc="left")
    ax.legend(fontsize=8, loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    for i, (va, vb) in enumerate(zip(df[a], df[b])):
        ax.text(va, i + 0.2, f" {va:.1f}", va="center", fontsize=7, color=BLUE)
        ax.text(vb, i - 0.2, f" {vb:.1f}", va="center", fontsize=7, color=ORANGE)


fig, axes = plt.subplots(2, 2, figsize=(22, 18))
axes = axes.ravel()
pair_bars(axes[0], PART_A, "long-stayer", "year-1 churner", "1. First year: % in a 60-day window",
          "long-stayer", f"year-1 churner (stayed {CHURNER_GAP_DAYS}+ days after that window)")
pair_bars(axes[1], PART_B.drop(index=["NPS promoter (9-10), of answers", "NPS detractor (0-6), of answers"]),
          "long-stayer", "long-tenure leaver", f"2. Recent: % in the {OPS_LOOKBACK_DAYS} days before leaving / reference day",
          "long-stayer", "long-tenure leaver")
pair_bars(axes[2], FAM, "long-stayer", "long-tenure leaver", f"3. App, days 1-{APP_LOOKBACK_DAYS} before (leavers deciding)",
          "long-stayer", "long-tenure leaver")
pair_bars(axes[3], FAM_EARLY, "long-stayer", "long-tenure leaver", f"4. App, days {APP_EARLY[0]}-{APP_EARLY[1]} before (a month earlier)",
          "long-stayer", "long-tenure leaver")
plt.tight_layout()
plt.show()
