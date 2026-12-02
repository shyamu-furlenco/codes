# =============================================================================
#  MATCHED WINDOWS: the same days after joining for churners and stayers (run the groups cell first)
#    churner : days 0 .. decision day - 1 (everything they did before placing the request)
#    stayer  : days 0 .. cut-off - 1, where the cut-off is drawn at random from the churners' decision days (and never later
#              than the stayer's own tenure), so both groups are looked at over the same spread of days after joining
#    early   : the same windows without their last LATE_DAYS days (only customers with at least 1 day left). Shows whether a
#              difference was there before the decision period or appears only in the final weeks before the request
# =============================================================================
rng = np.random.default_rng(SEED)
churn_days = K.loc[K["group"] == "churner", "decision_day_n"].to_numpy()
K["end_n"] = K["decision_day_n"]
st = K["group"] == "stayer"
K.loc[st, "end_n"] = np.minimum(rng.choice(churn_days, size=st.sum()), K.loc[st, "tenure_days"] + 1)
K["end_n"] = K["end_n"].astype(int)
K["early_end_n"] = K["end_n"] - LATE_DAYS
N = K["group"].value_counts()
N_EARLY = K[K["early_end_n"] >= 1]["group"].value_counts()
print("window length (days) by group:")
print(K.groupby("group")["end_n"].describe(percentiles=[.1, .5, .9]).round(0).to_string())
print(f"\nearly view (window minus the last {LATE_DAYS} days, at least 1 day left): {N_EARLY.to_dict()}")
