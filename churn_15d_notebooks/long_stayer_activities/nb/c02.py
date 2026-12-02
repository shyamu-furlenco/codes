# =============================================================================
#  1. SETTINGS: the only cell you normally edit
# =============================================================================
# cohort: customers whose first rental item was delivered or activated in these dates (same joining rule as churn_15d)
JOIN_FROM, JOIN_TO = "2024-01-01", "2025-11-30"     # JOIN_TO must be at least 365 days before the data date (checked below)
YEAR = 365                                          # long-stayers have held items at least this many days
PAID_GRACE_DAYS = 30                                # still paying = items paid up to at most 30 days before the data date
TEST_ACCOUNTS = [1243606]                           # internal test account (goes through the return flow for QA), left out

# Part A: first year after joining, in 60-day windows (days after joining, both ends included)
WINDOWS = [(0, 59), (60, 119), (120, 179), (180, 239), (240, 299)]
CHURNER_GAP_DAYS = 30             # a year-1 churner counts in a window only if they stayed this many days AFTER it (their last
                                  # weeks before leaving, with more tickets and late payments, are then never inside the window)

# Part B: recent behaviour (Aug-2026 on: app data exists from 27-Jun-2026, so a 30-day look-back fits)
RECENT_FROM = "2026-08-01"        # leavers: churning request on RECENT_FROM .. data date; stayers: a reference day in the same range
APP_LOOKBACK_DAYS = 30            # app events in the 30 days before the request / reference day
APP_EARLY = (31, 60)              # and, as a check, days 31-60 before it (a month before the decision period)
OPS_LOOKBACK_DAYS = 90            # orders, swaps, service requests, tickets, NPS in the 90 days before it

print(f"cohort {JOIN_FROM}..{JOIN_TO} | long-stayer = never placed a return request, still holds items, paid up to "
      f"{PAID_GRACE_DAYS} days before the data date | windows {WINDOWS} | recent part from {RECENT_FROM}")
