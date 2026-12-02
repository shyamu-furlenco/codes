# =============================================================================
#  OVERALL AND BY FAMILY (run the event screen first)
#    overall   per customer inside the matched window: days with any customer action, distinct actions, messages received;
#              share with no customer action at all
#    families  % of each group who did at least one event of the family (full window and early view)
# =============================================================================
act = UE[UE["event"].map(S["kind"]) == "customer action"]
msg = UE[UE["event"].map(S["kind"]) == "message we sent"]
per = pd.DataFrame({"action_days": ev[ev["event"].map(S["kind"]) == "customer action"].groupby("user_id")["day"].nunique(),
                    "distinct_actions": act.groupby("user_id")["event"].nunique(),
                    "messages_received": msg.groupby("user_id")["times"].sum()}).reindex(K["user_id"]).fillna(0)
per["group"], per["window_days"] = K["group"].to_numpy(), K["end_n"].to_numpy()
per["action_days_per_30"] = per["action_days"] / per["window_days"].clip(lower=1) * 30
OVERALL = per.groupby("group").agg(customers=("group", "size"), no_action_pct=("action_days", lambda s: round((s == 0).mean() * 100, 1)),
                                   median_window_days=("window_days", "median"), median_action_days=("action_days", "median"),
                                   action_days_per_30_days=("action_days_per_30", "mean"), median_distinct_actions=("distinct_actions", "median"),
                                   mean_messages_received=("messages_received", "mean")).round(1)
print("overall activity inside the matched windows:")
print(OVERALL.to_string())

fam_users = UE.assign(family=UE["event"].map(S["family"]))
fam = fam_users.groupby(["family", "group"])["user_id"].nunique().unstack(fill_value=0)
fam_e = fam_users[fam_users["early"]].groupby(["family", "group"])["user_id"].nunique().unstack(fill_value=0).reindex(fam.index, fill_value=0)
FAMS = pd.DataFrame({"events_in_family": S.groupby("family").size(),
                     "churner_%": fam["churner"] / nC * 100, "stayer_%": fam["stayer"] / nS * 100,
                     "early_churner_%": fam_e["churner"] / max(nCe, 1) * 100, "early_stayer_%": fam_e["stayer"] / max(nSe, 1) * 100})
FAMS["lift"] = FAMS["churner_%"] / FAMS["stayer_%"]
FAMS["early_lift"] = FAMS["early_churner_%"] / FAMS["early_stayer_%"]
FAMS = FAMS.round(2).sort_values("lift", ascending=False)
print("\n% of customers using each family (full window and early view):")
print(FAMS.to_string())
