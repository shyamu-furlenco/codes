"""Onboarding features as of the scoring day S (everything strictly before S, IST days after joining)."""
import numpy as np, pandas as pd
IST = pd.Timedelta(minutes=330)
SCHEDULED = ["DELIVERY_SCHEDULED", "OUT_FOR_DELIVERY", "DELIVERY_IN_TRANSIT"]
ONB_TICKETS = ["Installation not done", "Defective product delivered", "Delivery partially completed", "Delivery delayed beyond promised date",
               "Champ not responding", "Champ contact number not received", "Incorrect marking", "Damaged product received",
               "Wrong product delivered", "Visit time confirmation"]


def onboarding_features(D, never=999):
    acq = D.drop_duplicates("user_id").set_index("user_id")["acquired"]
    keys = D[["user_id", "scoring_day"]].rename(columns={"scoring_day": "S"})
    idx = pd.MultiIndex.from_frame(keys)
    day = lambda ts, uid: ((pd.to_datetime(ts, format="mixed") + IST).dt.normalize() - uid.map(acq)).dt.days
    # ---- delivery friction (SMS item state changes) ----
    it = pd.read_csv("ja2/item_delivery.csv"); it = it[it["user_id"].isin(acq.index)].copy(); it["day_n"] = day(it["at_utc"], it["user_id"])
    x = it.merge(keys, on="user_id"); x = x[x["day_n"] < x["S"]]
    g = lambda m: x[m].groupby(["user_id", "S"]).size()
    F = pd.DataFrame(index=idx)
    F["deliv_reschedules"] = g((x["to_state"] == "DELIVERY_TO_BE_SCHEDULED") & x["from_state"].isin(SCHEDULED))
    F["deliv_awaiting_stock"] = g(x["to_state"] == "AWAITING_STOCK")
    deliv = x[x["to_state"] == "DELIVERED"]
    F["deliv_last_delivery_day"] = deliv.groupby(["user_id", "S"])["day_n"].max().clip(lower=0)
    seen = x.groupby(["item_id", "user_id", "S"]).agg(delivered=("to_state", lambda s_: (s_ == "DELIVERED").any()),
                                                     cancelled=("to_state", lambda s_: (s_ == "CANCELLED").any())).reset_index()
    F["deliv_items_pending"] = seen[~seen["delivered"] & ~seen["cancelled"]].groupby(["user_id", "S"]).size()
    # ---- onboarding-issue tickets (Kapture, matched by phone / email inside Databricks) ----
    t = pd.read_csv("ja2/tickets.csv", parse_dates=["createDate"]); t = t[(t["status"] != "Junk") & t["user_id"].isin(acq.index)].copy()
    t["day_n"] = (t["createDate"] - t["user_id"].map(acq)).dt.days
    tx = t.merge(keys, on="user_id"); tx = tx[(tx["day_n"] < tx["S"]) & (tx["day_n"] >= -30)]
    F["ticket_onboarding_issue"] = tx[tx["d4"].isin(ONB_TICKETS)].groupby(["user_id", "S"]).size()
    # ---- service requests in the first week after joining (submitted = first UNDER_REVIEW; abandoned drafts left out) ----
    c = pd.read_csv("ja2/concerns.csv"); c = c[(c["vertical"] == "FURLENCO_RENTAL") & c["user_id"].isin(acq.index)]
    drafts = set(c.loc[(c["from_state"] == "SURVEY_RESPONSE_AWAITED") & (c["to_state"] == "CANCELLED"), "concern_id"])
    sub = c[(c["to_state"] == "UNDER_REVIEW") & ~c["concern_id"].isin(drafts)].copy()
    sub["day_n"] = day(sub["st_at"], sub["user_id"]); sub = sub.groupby(["concern_id", "user_id"])["day_n"].min().reset_index()
    cx = sub.merge(keys, on="user_id"); cx = cx[(cx["day_n"] < cx["S"]) & (cx["day_n"] <= 7)]
    F["concern_first_week"] = cx.groupby(["user_id", "S"]).size()
    F["deliv_last_delivery_day"] = F["deliv_last_delivery_day"].fillna(0)
    return F.reindex(idx).fillna(0).astype(int).reset_index(drop=True)
