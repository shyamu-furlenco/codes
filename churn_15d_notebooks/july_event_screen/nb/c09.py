# =============================================================================
#  CHARTS (run the event screen first)
#    1. the 25 customer actions most typical of churners (not circular, q < 0.05), by lift
#    2. the 25 customer actions most typical of stayers (q < 0.05), by lift
#    3. families: lift over the full window and in the early view (1 = no difference; log scale)
# =============================================================================
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#9aa0a6"


def pair_bars(ax, df, title):
    y = np.arange(len(df))
    ax.barh(y + 0.2, df["churner_%"], height=0.4, color=ORANGE, label=f"churners (n={nC:,})")
    ax.barh(y - 0.2, df["stayer_%"], height=0.4, color=BLUE, label=f"stayers (n={nS:,})")
    ax.set_yticks(y, [f"{e[:48]}  ({l:.1f}x)" for e, l in zip(df.index, df["lift"])], fontsize=8)
    ax.set_xlabel("% of customers who did it at least once (matched window)")
    ax.set_title(title, fontsize=10, loc="left")
    ax.legend(fontsize=8, loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)


ok = (S["kind"] == "customer action") & (S["signal"] != "too rare")
top_c = S[ok & ~S["circular"] & S["signal"].str.startswith("churner")].sort_values("lift", ascending=False).head(25).iloc[::-1]
top_s = S[ok & (S["signal"] == "stayer-leaning")].sort_values("lift").head(25).iloc[::-1]
fig, axes = plt.subplots(1, 3, figsize=(26, 10), gridspec_kw={"width_ratios": [1.2, 1.2, 1]})
pair_bars(axes[0], top_c, "1. Most typical of CHURNERS (not circular), lift in brackets")
pair_bars(axes[1], top_s, "2. Most typical of STAYERS, lift in brackets")
f = FAMS.sort_values("lift")
y = np.arange(len(f))
axes[2].barh(y + 0.2, f["lift"], height=0.4, color=ORANGE, label="full window")
axes[2].barh(y - 0.2, f["early_lift"], height=0.4, color=GREY, label=f"early view (without last {LATE_DAYS} days)")
axes[2].axvline(1, color="black", lw=0.8)
axes[2].set_xscale("log")
axes[2].set_yticks(y, f.index, fontsize=8)
axes[2].set_xlabel("lift: churner % / stayer % (log scale)")
axes[2].set_title("3. Families: churner vs stayer lift", fontsize=10, loc="left")
axes[2].legend(fontsize=8, loc="lower right", frameon=False)
axes[2].spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
