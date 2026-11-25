# Databricks notebook source
# MAGIC %md
# MAGIC # churn_15d_analysis: one-off findings on the August cohort
# MAGIC Churners and return events before their request, and the return-flow funnel (where churners could still be saved).
# MAGIC These do not affect the model.

# COMMAND ----------

# MAGIC %run ./churn_15d_config

# COMMAND ----------

# MAGIC %run ./churn_15d_features

# COMMAND ----------

# =============================================================================
#  CHURNERS AND RETURN EVENTS BEFORE THE REQUEST (run the setup and app-events cells first)
#    churners     : placed the churning request (the one behind the first FULL pickup) within 90 days of joining
#    return event : any return-flow event (return screen, PSMT pop-up, items, reason, retention pitch, offers,
#                   pickup quote / slot, success page). Every deeper step comes after the return screen, so the
#                   notebook's 5 return-flow events give the same split
#    before       : on a day (IST) before the request day. The request day itself holds the session that placed it
#  These churners can only be ranked early by the model if they did something in the app before the request.
# =============================================================================
RETURN_EVENTS = set(STEP_OF) | {SUBMITTED}
GROUPS = ["return events before the request day", "no return event before: only on the request day",
          "no return event before: none at all, even that day"]
churners_ = seen.loc[seen["outcome"] == OUTCOMES[0], ["user_id", "decision_day_n"]]
r_ = evd[evd["event"].isin(RETURN_EVENTS)].merge(churners_, on="user_id")
before_ = set(r_.loc[r_["day_n"] < r_["decision_day_n"], "user_id"])
on_day_ = set(r_.loc[r_["day_n"] == r_["decision_day_n"], "user_id"])
churners_ = churners_.assign(group=np.select([churners_["user_id"].isin(before_), churners_["user_id"].isin(on_day_)],
                                             GROUPS[:2], GROUPS[2]))

n_join, n_churn = len(k), int((k["outcome"] == OUTCOMES[0]).sum())
CHURNER_EVENTS = churners_["group"].value_counts().reindex(GROUPS).rename("churners").to_frame()
CHURNER_EVENTS.loc["no return event before the request day (total)"] = CHURNER_EVENTS.loc[GROUPS[1:], "churners"].sum()
CHURNER_EVENTS["share of churners %"] = (100 * CHURNER_EVENTS["churners"] / len(churners_)).round(1)
print(f"{n_join:,} joined in August 2026; {n_churn:,} ({n_churn / n_join:.1%}) churned within {CHURN_DAYS} days; "
      f"{len(churners_):,} of them have a MoEngage id (the rows below)")
print(CHURNER_EVENTS.to_string())

# by when the request was placed (days after joining)
REQ_BANDS, REQ_LABELS = [-1, 14, 30, 60, CHURN_DAYS], ["0-14", "15-30", "31-60", "61-90"]
CHURNER_EVENTS_BY_DAY = pd.crosstab(pd.cut(churners_["decision_day_n"], REQ_BANDS, labels=REQ_LABELS), churners_["group"],
                                    margins=True, margins_name="all").reindex(columns=GROUPS + ["all"])
CHURNER_EVENTS_BY_DAY["no return event before %"] = (100 * CHURNER_EVENTS_BY_DAY[GROUPS[1:]].sum(axis=1)
                                                    / CHURNER_EVENTS_BY_DAY["all"]).round(1)
CHURNER_EVENTS_BY_DAY.index.name, CHURNER_EVENTS_BY_DAY.columns.name = "request day after joining", None
print("\nby request day after joining:")
print(CHURNER_EVENTS_BY_DAY.to_string())
print(f"\nHOW TO READ: {CHURNER_EVENTS.iloc[-1]['share of churners %']:.1f}% of churners gave no return-flow signal "
      f"before the day they asked to leave. Most of them ({CHURNER_EVENTS.loc[GROUPS[1], 'churners']:,}) opened the return "
      f"flow for the first time in the session where they placed the request; {CHURNER_EVENTS.loc[GROUPS[2], 'churners']:,} "
      f"have no return event at all (request placed outside the app, or not tracked).")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Return-flow funnel: where to focus
# MAGIC Each bar is the customers who got at least that far into the return flow (churners counted up to their request day).
# MAGIC Orange = churned within 90 days, grey = did not. The right chart shows the churn rate of customers who left the funnel at
# MAGIC each point, and of everyone who saw the retention pitch, split by whether they accepted an offer.
# MAGIC Set `POPULATION = "past day 90"` to see only joiners whose 90 days have ended (final labels).

# COMMAND ----------

# =============================================================================
#  RETURN-FLOW FUNNEL: where customers go in the return flow, and where churners could still be saved
#  (run the setup and app-events cells first)
#    stages   : 0 joined -> 1 opened the return screen -> 2 selected items -> 3 selected a reason
#               -> 4 saw the retention pitch -> 5 declined the offers / pickup quote -> 6 submitted a return
#    reached  : the customer's deepest stage on days 0-90 after joining is this stage or deeper (so the funnel
#               only narrows; a missed tracking event in between does not break it)
#    window   : churners up to and including their request day (what they did after asking to leave is ignored);
#               everyone else days 0-90 (or to the data date)
#    churned  : placed the churning request within 90 days of joining (as in the setup cell)
#    POPULATION = "all" (every August joiner) or "past day 90" (only joiners whose 90 days have ended: final labels)
# =============================================================================
import matplotlib.pyplot as plt

POPULATION = "all"
FUNNEL_STEP = STEP_OF | {SUBMITTED: 6}
STAGES = ["0 joined", "1 opened the return screen", "2 selected items", "3 selected a reason", "4 saw the retention pitch",
          "5 declined the offers / pickup quote", "6 submitted a return"]
ACCEPT = "Returns Scratch Card CTA Apply offer Clicked"

pop = seen[["user_id", "acquired", "outcome", "decision_day_n"]].copy()
pop["churned"] = pop["outcome"] == OUTCOMES[0]
if POPULATION == "past day 90":
    pop = pop[pop["acquired"] + pd.Timedelta(days=CHURN_DAYS) <= DATA_END]
fx = evd[evd["event"].isin(FUNNEL_STEP)].merge(pop[["user_id", "churned", "decision_day_n"]], on="user_id")
fx = fx[~fx["churned"] | (fx["day_n"] <= fx["decision_day_n"])]
pop["deepest"] = pop["user_id"].map(fx.assign(stage=fx["event"].map(FUNNEL_STEP)).groupby("user_id")["stage"].max()).fillna(0).astype(int)
pop["accepted_offer"] = pop["user_id"].isin(fx.loc[fx["event"] == ACCEPT, "user_id"])

rows = []
for s, name in enumerate(STAGES):
    reached, stopped = pop[pop["deepest"] >= s], pop[pop["deepest"] == s]
    rows.append({"stage": name, "customers": len(reached), "churned": int(reached["churned"].sum()),
                 "churn rate %": 100 * reached["churned"].mean(),
                 "stopped here": len(stopped), "churned among stopped here": int(stopped["churned"].sum()),
                 "churn rate of stopped %": 100 * stopped["churned"].mean() if len(stopped) else np.nan})
FUNNEL = pd.DataFrame(rows).set_index("stage")
FUNNEL.insert(1, "% of joiners", 100 * FUNNEL["customers"] / len(pop))
FUNNEL.insert(2, "% of previous stage", 100 * FUNNEL["customers"] / FUNNEL["customers"].shift())
FUNNEL.insert(5, "% of all churners", 100 * FUNNEL["churned"] / pop["churned"].sum())
pitch = pop[pop["deepest"] >= 4]
PITCH = (pitch.groupby(pitch["accepted_offer"].map({True: "accepted an offer", False: "did not accept"}))["churned"]
         .agg(customers="size", churned="sum", churn_rate_pct="mean"))
PITCH["churn_rate_pct"] = (100 * PITCH["churn_rate_pct"]).round(1)
print(f"{POPULATION}: {len(pop):,} August joiners, {int(pop['churned'].sum()):,} churned within {CHURN_DAYS} days")
print(FUNNEL.round(1).to_string())
print("\nat the retention pitch (stage 4 or deeper):")
print(PITCH.to_string())

# ---- where to focus (computed) ----
n_ch = pop["churned"].sum()
p4, p5, p6 = (FUNNEL.loc[STAGES[i]] for i in (4, 5, 6))
acc_n = int(PITCH.loc["accepted an offer", "customers"]) if "accepted an offer" in PITCH.index else 0
print(f"\nWHERE TO FOCUS:\n"
      f" 1. Retention pitch: {p4['churned'] / n_ch:.0%} of all churners see it, but only {acc_n:,} of {int(p4['customers']):,} "
      f"customers who see it ({acc_n / p4['customers']:.1%}) accept an offer. Accepting: "
      f"{PITCH['churn_rate_pct'].get('accepted an offer', np.nan):.1f}% churn vs "
      f"{PITCH['churn_rate_pct'].get('did not accept', np.nan):.1f}% when not accepted.\n"
      f" 2. Declined the offers but did not submit: {int(p5['stopped here']):,} customers, "
      f"{p5['churn rate of stopped %']:.1f}% churn later: a follow-up after the decline can still reach them.\n"
      f" 3. Submitted a return but did not churn: {int(p6['customers'] - p6['churned']):,} of {int(p6['customers']):,} "
      f"submitters (partial returns or cancelled requests): the save after the request is a third point.\n"
      f" 4. Opened the return screen only: {int(FUNNEL.loc[STAGES[1], 'stopped here']):,} customers stop there at "
      f"{FUNNEL.loc[STAGES[1], 'churn rate of stopped %']:.1f}% churn: mostly browsing, low priority.")

# ---- chart 1: funnel (bar width = customers; orange = churned, grey = did not churn) ----
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
CH_C, ST_C = "#eb6834", "#c9c8c2"
f_ = FUNNEL.iloc[1:]                                          # the joined bar would dwarf the others; it is in the title
fig, axes = plt.subplots(1, 2, figsize=(17, 6.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.6, 1]})
ax = axes[0]
maxw = f_["customers"].max()
for i, (name, r) in enumerate(f_.iterrows()):
    yy = len(f_) - 1 - i
    stay = r["customers"] - r["churned"]
    ax.barh(yy, r["churned"], left=-r["customers"] / 2, color=CH_C, height=0.72)
    ax.barh(yy, stay, left=-r["customers"] / 2 + r["churned"], color=ST_C, height=0.72)
    ax.text(-maxw / 2 - maxw * 0.02, yy, name, ha="right", va="center", fontsize=10, color=INK)
    prev = f"  ({r['% of joiners']:.0f}% of joiners)" if i == 0 else f"  ({r['% of previous stage']:.0f}% of previous)"
    ax.text(maxw / 2 + maxw * 0.02, yy, f"{int(r['customers']):,}{prev}\n{int(r['churned']):,} churned = {r['churn rate %']:.0f}%",
            ha="left", va="center", fontsize=9, color=INK)
ax.set_xlim(-maxw * 1.25, maxw * 1.05)
ax.axis("off")
ax.set_title(f"Return-flow funnel, August-2026 joiners ({POPULATION}): {len(pop):,} joined, {int(n_ch):,} churned in {CHURN_DAYS} days\n"
             f"bar = customers who reached the stage; orange = churned, grey = did not churn", loc="left", fontsize=11, color=INK)

# ---- chart 2: where customers leave the funnel, and the pitch outcome ----
ax = axes[1]
leave = pd.DataFrame({
    "label": ["opened screen only", "selected items, no reason", "reason, no pitch", "saw pitch, did not decline",
              "declined offers, did not submit", "pitch: accepted an offer", "pitch: did not accept"],
    "customers": list(FUNNEL["stopped here"].iloc[1:6]) + list(PITCH["customers"].reindex(["accepted an offer", "did not accept"]).fillna(0)),
    "rate": list(FUNNEL["churn rate of stopped %"].iloc[1:6]) + list(PITCH["churn_rate_pct"].reindex(["accepted an offer", "did not accept"]))})
leave = leave.iloc[::-1].reset_index(drop=True)
bars = ax.barh(leave["label"], leave["rate"], color=[CH_C if "pitch:" in l else "#2a78d6" for l in leave["label"]])
for yy, (v, n) in enumerate(zip(leave["rate"], leave["customers"])):
    ax.text(0 if pd.isna(v) else v, yy, f" {0 if pd.isna(v) else v:.1f}%  (n={int(n):,})", va="center", fontsize=9, color=INK)
ax.set_xlim(0, np.nanmax(leave["rate"]) * 1.45)
ax.tick_params(axis="y", labelsize=9.5, colors=INK)
ax.tick_params(axis="x", colors=MUTED)
ax.set_facecolor(SURFACE)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
ax.set_xlabel("churn rate within 90 days, %", color=MUTED)
ax.set_title("Churn rate within 90 days\nblue = left the funnel at that point\n"
             "orange = saw the retention pitch: accepted an offer or not", loc="left", fontsize=11, color=INK)
fig.tight_layout()
plt.show()