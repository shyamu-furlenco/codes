# =============================================================================
#  LONG-STAYERS AT A GLANCE: what they do, with no comparison (run the activity-table cell first)
#    ever         = % of long-stayers who did it at least once since joining (or since the source starts, if later)
#    last 12 mon. = % who did it in the 365 days up to the data date (sources that start later than that are shown as n/a)
#    autopay on now = a rental autopay mandate still active today
# =============================================================================
ls_ids = LS["user_id"]
e_ls = EV[EV["user_id"].isin(ls_ids)]
recent_from = DATA_END - pd.Timedelta(days=YEAR - 1)
GLANCE = pd.DataFrame({
    "ever (%)": e_ls.groupby("activity")["user_id"].nunique() / len(ls_ids) * 100,
    "last 12 months (%)": e_ls[e_ls["day"] >= recent_from].groupby("activity")["user_id"].nunique() / len(ls_ids) * 100,
}).reindex(ACTIVITIES.index)
GLANCE.loc["had autopay on", "ever (%)"] = M[M["user_id"].isin(ls_ids)]["user_id"].nunique() / len(ls_ids) * 100
GLANCE.loc["had autopay on", "last 12 months (%)"] = np.nan
GLANCE.loc[ACTIVITIES["from"] > recent_from, "last 12 months (%)"] = np.nan
GLANCE = ACTIVITIES[["kind", "from"]].assign(**{"from": ACTIVITIES["from"].dt.strftime("%b-%Y")}).join(GLANCE.round(1))
print(f"{len(ls_ids):,} long-stayers; median {LS['tenure_days'].median():.0f} days with us, median {LS['items_held'].median():.0f} items held")
print(f"autopay on now: {M[M['user_id'].isin(ls_ids) & (M['status'] == 2)]['user_id'].nunique() / len(ls_ids):.0%} of long-stayers")
print(GLANCE.to_string())
