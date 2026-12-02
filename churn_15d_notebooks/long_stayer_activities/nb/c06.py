# =============================================================================
#  PART A: FIRST YEAR. What long-stayers do vs year-1 churners, in the same 60-day windows after joining
#    a customer counts in a window only if they were with us for the WHOLE window:
#      long-stayers                 all (they stayed 365+ days)
#      year-1 churners              only those whose churning request came at least CHURNER_GAP_DAYS AFTER the window ended
#                                   (and before day 365), so both groups had the same time to act and a churner's last weeks
#                                   before leaving are never inside the window; the difference is "leaves later this year" vs "stays"
#    'paid ahead: 6 / 12 months' are partly built in: a customer who prepays 6-12 months can hardly leave inside year 1
#      side groups                  all
#    and only if the activity's source has data for the whole window (window start on or after the source's 'from' date)
#    share = customers who did the activity at least once in the window / customers counted in that window
#    pooled = all windows together (customer-window rows), i.e. "in a typical 60-day stretch of the first year"
# =============================================================================
A_GROUPS = ["long-stayer", "year-1 churner", "never returned, not paying", "cancelled requests only"]
base = k[k["group"].isin(A_GROUPS)][["user_id", "group", "acquired", "decision_day_n"]]
WLAB = [f"days {w0}-{w1}" for w0, w1 in WINDOWS]
rows = []
for (w0, w1), lab in zip(WINDOWS, WLAB):
    b = base[(base["group"] != "year-1 churner") | (base["decision_day_n"] > w1 + CHURNER_GAP_DAYS)].assign(window=lab, w0=w0, w1=w1)
    rows.append(b)
CW = pd.concat(rows, ignore_index=True)                                         # customer-window rows
CW["window"] = pd.Categorical(CW["window"], categories=WLAB, ordered=True)
CW["w_start"] = CW["acquired"] + pd.to_timedelta(CW["w0"], unit="D")


def window_of(day_n):
    """Window label for days after joining (NaN outside the windows)."""
    lab = pd.Series(np.nan, index=day_n.index, dtype=object)
    for (w0, w1), name in zip(WINDOWS, WLAB):
        lab[(day_n >= w0) & (day_n <= w1)] = name
    return lab


def window_flags(cw, ev, mand):
    """1 if the customer did the activity in the window, NaN if the source has no data for that window."""
    e = ev.assign(window=window_of(ev["day_n"])).dropna(subset=["window"])[["user_id", "window", "activity"]].drop_duplicates()
    e = e.assign(hit=1.0).pivot_table(index=["user_id", "window"], columns="activity", values="hit", aggfunc="max")
    keys = pd.MultiIndex.from_arrays([cw["user_id"], cw["window"].astype(str)])
    out = pd.DataFrame({a: (e[a].reindex(keys).to_numpy() if a in e else np.nan) for a in ACTIVITIES.index}, index=cw.index).fillna(0.0)
    m = mand.merge(cw[["user_id", "w0", "w1"]].reset_index(), on="user_id")
    on = m[(m["on_n"] <= m["w1"]) & (m["off_n"] >= m["w0"])].groupby("index").size()
    out["had autopay on"] = on.reindex(cw.index).fillna(0).gt(0).astype(float)
    for a in ACTIVITIES.index:
        out.loc[cw["w_start"] < ACTIVITIES.at[a, "from"], a] = np.nan
    return out


FL = window_flags(CW, EV, M)
CWF = pd.concat([CW, FL], axis=1)
share = CWF.groupby("group")[list(ACTIVITIES.index)].mean().T.reindex(columns=A_GROUPS)
n_rows = CWF.groupby("group")[list(ACTIVITIES.index)].count().T.reindex(columns=A_GROUPS)
PART_A = ACTIVITIES[["kind"]].join((share * 100).round(1))
PART_A["stayer vs churner (x)"] = (share["long-stayer"] / share["year-1 churner"]).round(2)
PART_A["churner rows"] = n_rows["year-1 churner"]
print("PART A: % of customers doing each activity in a 60-day window of their first year (pooled over windows)")
print(f"customer-window rows: {CW.groupby('group').size().reindex(A_GROUPS).to_dict()}")
print(PART_A.to_string())

# per window, long-stayers vs year-1 churners (the pooled numbers above could hide a trend over the year)
BY_WIN = (CWF[CWF["group"].isin(["long-stayer", "year-1 churner"])].groupby(["window", "group"], observed=True)[list(ACTIVITIES.index)].mean() * 100).round(1)
print("\nby window (%):")
print(BY_WIN.T.to_string())
