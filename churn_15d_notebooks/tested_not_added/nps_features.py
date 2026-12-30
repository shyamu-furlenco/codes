import numpy as np, pandas as pd
def nps_features(D, path="ja2/nps.csv", never=999):
    n = pd.read_csv(path); acq = D.drop_duplicates("user_id").set_index("user_id")["acquired"]
    n = n[n["user_id"].isin(acq.index)].copy()
    n["day_n"] = ((pd.to_datetime(n["created_at_utc"], utc=True, format="mixed").dt.tz_localize(None) + pd.Timedelta(minutes=330)).dt.normalize()
                  - n["user_id"].map(acq)).dt.days
    keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"})
    x = n.merge(keys, on="user_id"); x = x[x["day_n"] < x["S"]].sort_values(["user_id", "S", "day_n"])
    last = x.groupby(["user_id", "S"]).tail(1).copy(); last["since"] = last["S"] - last["day_n"]; last = last.set_index(["user_id", "S"])
    F = pd.DataFrame({"nps_responses": x.groupby(["user_id", "S"]).size(), "nps_last_score": last["score"],
                      "nps_days_since_last": last["since"],
                      "nps_complaint": x[x["better"].notna()].groupby(["user_id", "S"]).size()})
    F = F.reindex(pd.MultiIndex.from_frame(keys))
    F["nps_detractor"] = F["nps_last_score"].le(6).astype(int); F["nps_passive"] = F["nps_last_score"].between(7, 8).astype(int)
    F["nps_promoter"] = F["nps_last_score"].ge(9).astype(int)
    F["nps_days_since_last"] = F["nps_days_since_last"].fillna(never)
    return F.fillna(0).astype(int).reset_index(drop=True)
