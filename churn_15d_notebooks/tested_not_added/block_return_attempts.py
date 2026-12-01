# =============================================================================
#  OPTIONAL BLOCK: RETURN ATTEMPTS (started to leave, then stopped)   added 01-Dec-2026, version v12
#  TO DROP IT FROM THE MODEL: remove "return attempts" from CURRENT_BLOCKS in the Settings cell.
#  TO REMOVE IT COMPLETELY: delete this cell and remove "return attempts" from ALL_BLOCK_NAMES and CURRENT_BLOCKS.
#    source  : the return requests read by the eligibility cell above (RQ: first PENDING / CANCELLED day of every return item,
#              IST days after joining) and the MoEngage event "Returns Scratch Card CTA Apply offer Clicked" (app-events cell)
#    request : one request = one customer x the day it was placed, so a 3-item request counts once
#    features, all from what happened BEFORE the scoring day S:
#      return_requests_cancelled  requests placed and fully cancelled before S. A request cancelled and placed again within
#                                 1 day is a reschedule, not a change of mind: left out once the new request is known (before S)
#      return_cancel_days_since   days from the last such cancellation to S (999 = never)
#      retention_offer_accepted   days on which the customer accepted a retention offer in the return flow (exported before S)
#    why     : someone who already tried to leave and was talked out of it is a specific signal
#              (July + August joiners: 23.0% churned later vs 15.7% of all customers; rare, about 1% of customers)
# =============================================================================
ATTEMPT_BLOCK = "return attempts"
ATTEMPT_FEATURES = ["return_requests_cancelled", "return_cancel_days_since", "retention_offer_accepted"]
OFFER_EVENT = "Returns Scratch Card CTA Apply offer Clicked"

REQ_DAYS = (RQ.groupby(["user_id", "placed_n"])
            .agg(all_cancelled=("cancelled_n", lambda s_: bool(s_.notna().all())), cancel_n=("cancelled_n", "max"))
            .reset_index())
CANCELLED_REQ = REQ_DAYS.loc[REQ_DAYS["all_cancelled"], ["user_id", "placed_n", "cancel_n"]]
OFFERS = evd.loc[evd["event"] == OFFER_EVENT, ["user_id", "day_n", "avail_n"]].drop_duplicates()


def build_return_attempts(keys):
    """Return-attempt features per (user_id, S) row of `keys`, from what happened before S."""
    cx = CANCELLED_REQ.merge(keys, on="user_id")
    cx = cx[cx["cancel_n"] < cx["S"]]
    nx = cx.merge(REQ_DAYS[["user_id", "placed_n"]].rename(columns={"placed_n": "next_n"}), on="user_id")
    nx = nx[(nx["next_n"] > nx["placed_n"]) & (nx["next_n"] - nx["cancel_n"]).between(0, 1) & (nx["next_n"] < nx["S"])]
    cx = cx.merge(nx[["user_id", "S", "placed_n"]].drop_duplicates().assign(resched=True), on=["user_id", "S", "placed_n"], how="left")
    cx = cx[cx["resched"].isna()]
    out = pd.DataFrame({"return_requests_cancelled": cx.groupby(["user_id", "S"]).size(),
                        "return_cancel_days_since": (cx["S"] - cx["cancel_n"]).groupby([cx["user_id"], cx["S"]]).min()})
    ox = OFFERS.merge(keys, on="user_id")
    ox = ox[(ox["day_n"] < ox["S"]) & (ox["avail_n"] < ox["S"])]
    out = out.join(ox.groupby(["user_id", "S"])["day_n"].nunique().rename("retention_offer_accepted"), how="outer")
    out = out.reindex(pd.MultiIndex.from_frame(keys[["user_id", "S"]]))
    out["return_cancel_days_since"] = out["return_cancel_days_since"].fillna(NEVER)
    return out.fillna(0).astype(int)[ATTEMPT_FEATURES]


OPTIONAL_BLOCKS[ATTEMPT_BLOCK] = {"features": ATTEMPT_FEATURES, "build": build_return_attempts}
print(f"return attempts: {len(CANCELLED_REQ):,} fully cancelled requests from {CANCELLED_REQ['user_id'].nunique():,} customers; "
      f"retention offers accepted by {OFFERS['user_id'].nunique():,} customers")
print(f"block '{ATTEMPT_BLOCK}' registered: {ATTEMPT_FEATURES}")
