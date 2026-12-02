# =============================================================================
#  1. SETTINGS: the only cell you normally edit
# =============================================================================
JOIN_FROM, JOIN_TO = "2026-07-01", "2026-07-31"     # July-2026 joiners (MoEngage data starts 27-Jun-2026, so day 0 is covered)
PAID_GRACE_DAYS = 30            # stayer = still paying: items paid up to at most 30 days before the data date
TEST_ACCOUNTS = [1243606]       # internal test account (goes through the return flow for QA), left out
LATE_DAYS = 14                  # 'early' view leaves out the last 14 days before the request (and the same for stayers)
MIN_DOERS = 30                  # an event done by fewer customers than this (both groups together) is marked 'too rare'
SEED = 7                        # random draw of the stayers' matched cut-off days
CSV_PATH = "/Workspace/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/july_event_screen.csv"

print(f"July joiners {JOIN_FROM}..{JOIN_TO} | churner = request behind the first FULL pickup | stayer = never requested a return, "
      f"holds items, paid within {PAID_GRACE_DAYS} days | early view drops the last {LATE_DAYS} days")
