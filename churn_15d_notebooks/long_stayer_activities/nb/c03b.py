# ---- pandas from here ----
DATA_END = pd.Timestamp(refreshed).normalize() - pd.Timedelta(days=1)        # last full day of data
assert pd.Timestamp(JOIN_TO) <= DATA_END - pd.Timedelta(days=YEAR), "JOIN_TO must be at least YEAR days before the data date"

k = cohort.assign(acquired=pd.to_datetime(cohort["acquired"]))
k = k[~k["user_id"].isin(TEST_ACCOUNTS)].reset_index(drop=True)
acq = k.set_index("user_id")["acquired"]

# return requests: any state; first request ever, and whether all of them were cancelled
rq = requests[requests["user_id"].isin(acq.index)].assign(day=lambda x: ist_day(x["created_at"]))
rq_user = rq.groupby("user_id").agg(n_requests=("return_id", "size"), n_cancelled=("state", lambda s: (s == "CANCELLED").sum()),
                                    first_request_day=("day", "min"))

# items held today, and the date they are paid up to
held = items_now[items_now["state"].isin(HELD)].assign(charged_till_date=lambda x: pd.to_datetime(x["charged_till_date"]))
held_user = held.groupby("user_id").agg(items_held=("item_id", "size"), paid_till=("charged_till_date", "max"))

# churning request: the request behind the first FULL pickup on or after joining (same as churn_15d)
fr = full_req.assign(pickup_date=pd.to_datetime(full_req["pickup_date"]), decision_day=ist_day(full_req["requested_at"]))
fr = fr.merge(k[["user_id", "acquired"]], on="user_id")
fr = fr[fr["pickup_date"] >= fr["acquired"]]
first_churn = fr.sort_values(["user_id", "pickup_date", "decision_day"], kind="mergesort").drop_duplicates("user_id").set_index("user_id")

k = k.join(rq_user, on="user_id").join(held_user, on="user_id")
k["n_requests"] = k["n_requests"].fillna(0).astype(int)
k["items_held"] = k["items_held"].fillna(0).astype(int)
k["decision_day"] = k["user_id"].map(first_churn["decision_day"])
k["decision_day_n"] = (k["decision_day"] - k["acquired"]).dt.days
k["tenure_days"] = (DATA_END - k["acquired"]).dt.days
paying = k["paid_till"] >= DATA_END - pd.Timedelta(days=PAID_GRACE_DAYS)
never_req, holds = k["n_requests"] == 0, k["items_held"] > 0
first_req_is_churn = k["first_request_day"] >= k["decision_day"]          # no return request before the churning one

GROUPS = ["long-stayer", "year-1 churner", "never returned, not paying", "cancelled requests only", "long-tenure leaver"]
k["group"] = np.select(
    [k["decision_day_n"].between(0, YEAR - 1),
     never_req & holds & paying,
     never_req & holds & ~paying,
     (k["n_requests"] > 0) & (k["n_requests"] == k["n_cancelled"]) & holds,
     (k["decision_day"] >= pd.Timestamp(RECENT_FROM)) & (k["decision_day_n"] >= YEAR) & first_req_is_churn],
    ["year-1 churner", "long-stayer", "never returned, not paying", "cancelled requests only", "long-tenure leaver"], "other")
LS = k[k["group"] == "long-stayer"]

summary = (k.groupby("group").agg(customers=("user_id", "size"), median_tenure_days=("tenure_days", "median"),
                                  median_items_held=("items_held", "median"), median_decision_day=("decision_day_n", "median"))
           .reindex(GROUPS + ["other"]))
summary["share_of_joiners"] = (summary["customers"] / len(k)).round(3)
print(f"data to {DATA_END:%d-%b-%Y}: {len(k):,} customers joined {JOIN_FROM} .. {JOIN_TO}")
print(summary.to_string())
print(f"\nlong-stayers by joining year: {LS['acquired'].dt.year.value_counts().sort_index().to_dict()}")
unpaid = (DATA_END - k.loc[k['group'] == 'never returned, not paying', 'paid_till']).dt.days
print(f"'never returned, not paying': median {unpaid.median():.0f} days unpaid; {(unpaid > 180).mean():.0%} unpaid for 180+ days")
