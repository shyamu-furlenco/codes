# =============================================================================
#  PART B: RECENT BEHAVIOUR. Long-stayers vs long-tenure leavers (both with us 365+ days), Aug-2026 onwards
#    leavers   : reference day = the day of their churning request (on RECENT_FROM .. data date, 365+ days after joining,
#                their first return request ever)
#    stayers   : reference day spread evenly over the same dates (RECENT_FROM + user_id mod number of days), so both groups
#                are looked at over the same calendar weeks
#    look-back : orders, swaps, service requests, tickets, payments, NPS in the OPS_LOOKBACK_DAYS before the reference day
#                (the reference day itself left out); an activity is shown only if its source covers the whole look-back
#    careful   : for leavers the look-back ends in the decision to leave; return-related tickets there are part of
#                leaving (circular), not a cause
# =============================================================================
n_days = (DATA_END - pd.Timestamp(RECENT_FROM)).days + 1
B = k[k["group"].isin(["long-stayer", "long-tenure leaver"])][["user_id", "group", "acquired", "decision_day"]].copy()
B["ref_day"] = np.where(B["group"] == "long-tenure leaver", B["decision_day"],
                        pd.Timestamp(RECENT_FROM) + pd.to_timedelta(B["user_id"] % n_days, unit="D"))
B["ref_day"] = pd.to_datetime(B["ref_day"])
B["ref_n"] = (B["ref_day"] - B["acquired"]).dt.days
print(f"part B: {B['group'].value_counts().to_dict()}; reference days by month:")
print(B.groupby(["group", B["ref_day"].dt.to_period("M")]).size().unstack(0).to_string())

look_from = B["ref_day"].min() - pd.Timedelta(days=OPS_LOOKBACK_DAYS)
e = EV.merge(B[["user_id", "ref_n"]], on="user_id")
e = e[(e["day_n"] < e["ref_n"]) & (e["day_n"] >= e["ref_n"] - OPS_LOOKBACK_DAYS)]
hit = e.groupby(["user_id", "activity"]).size().unstack(fill_value=0).gt(0).astype(float)
FB = hit.reindex(B["user_id"]).fillna(0.0).reindex(columns=ACTIVITIES.index, fill_value=0.0)
m = M.merge(B[["user_id", "ref_n"]], on="user_id")
FB["had autopay on"] = (m[(m["on_n"] < m["ref_n"]) & (m["off_n"] >= m["ref_n"] - OPS_LOOKBACK_DAYS)].groupby("user_id").size()
                        .reindex(B["user_id"]).fillna(0).gt(0).astype(float).to_numpy())
for a in ACTIVITIES.index:
    if ACTIVITIES.at[a, "from"] > look_from:
        FB[a] = np.nan
FB.index = B.index

# NPS: answered in the look-back, and the latest score given before the reference day
nx = nps.assign(day=ist_day(nps["created_at"]), score=pd.to_numeric(nps["score"], errors="coerce")).merge(B[["user_id", "ref_day"]], on="user_id")
nx = nx[(nx["day"] < nx["ref_day"]) & (nx["day"] >= nx["ref_day"] - pd.Timedelta(days=OPS_LOOKBACK_DAYS))].sort_values("day")
last = nx.drop_duplicates("user_id", keep="last").set_index("user_id")["score"]
sc = B["user_id"].map(last)
FB["answered NPS"] = sc.notna().astype(float)
FB["NPS promoter (9-10), of answers"] = np.where(sc.notna(), (sc >= 9).astype(float), np.nan)
FB["NPS detractor (0-6), of answers"] = np.where(sc.notna(), (sc <= 6).astype(float), np.nan)

BF = pd.concat([B, FB], axis=1)
cols = list(FB.columns)
PART_B = (BF.groupby("group")[cols].mean().T * 100).round(1).reindex(columns=["long-stayer", "long-tenure leaver"])
PART_B.insert(0, "kind", ACTIVITIES["kind"].reindex(PART_B.index).fillna("feedback"))
PART_B["stayer vs leaver (x)"] = (PART_B["long-stayer"] / PART_B["long-tenure leaver"]).round(2)
print(f"\nPART B: % doing each activity in the {OPS_LOOKBACK_DAYS} days before the reference day")
print(PART_B.to_string())
nps_mean = BF.assign(score=sc).groupby("group")["score"].agg(["count", "mean", "median"]).round(2)
print("\nNPS score in the look-back (latest answer):"); print(nps_mean.to_string())
