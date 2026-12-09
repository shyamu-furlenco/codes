import json, os
os.makedirs("out47", exist_ok=True)
def load(d, n): return json.load(open(f"{d}/churn_45d_{n}.ipynb"))
def rep(nb, i, old, new, count=1):
    s = "".join(nb["cells"][i]["source"]); assert s.count(old) == count, (i, old[:60], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
CH = ("v17: scoring starts on day 1 and repeats every 7 days: SCORING_DAYS 7, 14, ... 42 -> 1, 8, 15, 22, 29, 36, 43 (the last window, day 43, covers days 43-45). "
      "Customers who ask to leave on days 1-6 are now scored and counted as churners. Same 45-day horizon and 7-day window. New optional setting ALERT_SHARE_BY_DAY "
      "(per-day call budget in the alert simulation; empty = 10% of customers on every scoring day, as before). Scores are not comparable with v15 / v16 (more rows, more churners; the day 1 and 8 rows have little history).")
m = load("out46", "model")
rep(m, 1, 'VERSION = "v16"', 'VERSION = "v17"')
s = "".join(m["cells"][1]["source"]); a = s.index('CHANGE = ('); b = s.index('\n\n', a); m["cells"][1]["source"] = (s[:a] + 'CHANGE = ("' + CH + '")' + s[b:]).splitlines(True)
rep(m, 1, "FIRST_SCORING_DAY = 7           # first weekly score (14 up to v15). Day 7 catches customers who leave in week 2, but the row has little history\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 7, 14, 21, 28, 35, 42 (v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)",
    "FIRST_SCORING_DAY = 1           # first weekly score (7 in v16, 14 in v15). The early rows (day 1, 8) have little history, so they are weak; see ALERT_SHARE_BY_DAY\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 1, 8, 15, 22, 29, 36, 43 (v16: 7 .. 42; v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)\n"
    "ALERT_SHARE_BY_DAY = {}         # alert simulation only: share of customers flagged on a scoring day, e.g. {1: 0.02, 8: 0.02, 15: 0.05}; days not listed use 10% (scaled by the gap between scoring days)")
rep(m, 0, "(7, 14, 21, 28, 35, 42 from v16; 14 ... 42 in v15; 14 ... 84 up to v14.1)", "(1, 8, 15, 22, 29, 36, 43 from v17; 7 ... 42 in v16; 14 ... 42 in v15; 14 ... 84 up to v14.1)")
rep(m, 16, "         <= ALERT_SHARE * pd.Series(sday).map(pd.Series(sday).value_counts())).to_numpy()",
    "         <= pd.Series(sday).map(lambda s_: ALERT_SHARE_BY_DAY.get(int(s_), ALERT_SHARE)) * pd.Series(sday).map(pd.Series(sday).value_counts())).to_numpy()")
rep(m, 16, '"share flagged per scoring day %": round(100 * ALERT_SHARE, 2),',
    '"share flagged per scoring day %": (round(100 * ALERT_SHARE, 2) if not ALERT_SHARE_BY_DAY else ", ".join(f"day {int(s_)}: {100 * ALERT_SHARE_BY_DAY.get(int(s_), ALERT_SHARE):g}" for s_ in sorted(set(sday)))),')
rep(m, 18, '"scoring_days": ", ".join(str(s_) for s_ in SCORING_DAYS)})', '"scoring_days": ", ".join(str(s_) for s_ in SCORING_DAYS), "alert_share_by_day": str(ALERT_SHARE_BY_DAY)})')
json.dump(m, open("out47/churn_45d_model.ipynb", "w"), indent=1)
o = load("out46", "oot_test")
rep(o, 1, 'VERSION = "v16"', 'VERSION = "v17"')
rep(o, 1, "TEST_SCORING_DAYS = [7, 14, 21, 28, 35]                 # scoring days measured on the test months (first 5 weekly scores)",
    "TEST_SCORING_DAYS = [1, 8, 15, 22, 29, 36]                 # scoring days measured on the test months (first 6 weekly scores)")
rep(o, 1, "FIRST_SCORING_DAY = 7           # first weekly score (14 up to v15); keep equal to churn_45d_model\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 7, 14, 21, 28, 35, 42 (v15: 14 .. 42)",
    "FIRST_SCORING_DAY = 1           # first weekly score (7 in v16, 14 in v15); keep equal to churn_45d_model\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 1, 8, 15, 22, 29, 36, 43")
rep(o, 1, "test September joiners on scoring days 7-35", "test September joiners on scoring days 1-36")
rep(o, 0, "days 7, 14, 21, 28, 35 after joining)", "days 1, 8, 15, 22, 29, 36 after joining)")
json.dump(o, open("out47/churn_45d_oot_test.ipynb", "w"), indent=1)
h = load("out46", "history")
t = "".join(h["cells"][2]["source"]); k = t.index("| v16 | 09-Dec |"); e = t.index("\n", k)
row = ("\n| v17 | 09-Dec | **Scoring starts on day 1 and repeats every 7 days** (`FIRST_SCORING_DAY` 7 -> 1): scoring days 1, 8, 15, 22, 29, 36, 43 (last window covers days 43-45). Customers who ask to leave on days 1-6 are now scored and counted as churners (July: 506 -> 561 churners, 106,311 -> 124,212 rows). "
       "New setting `ALERT_SHARE_BY_DAY` (per-day call budget in the alert simulation; empty = 10% every day). Same features, models, 45-day horizon and 7-day window. **Scores are NOT comparable with v15 / v16.** July-only local run: gradient boosting PR-AUC 0.071, riskiest 2%: precision 7.3%, recall 32.4%. Calling 10% every day reaches 280 of the 570 leavers with 12,421 calls; calling only 2% on days 1 and 8 and 5% on day 15 reaches 255 with 8,658 calls | same models | see the MLflow run `v17 \\| 7-day window` | – | – | – | – |")
h["cells"][2]["source"] = (t[:e] + row + t[e:]).splitlines(True)
rep(h, 3, "**every week, on days 7, 14, 21, 28, 35, 42** after joining (v16; v15: 14 ... 42; v11", "**every week, on days 1, 8, 15, 22, 29, 36, 43** after joining (v17; v16: 7 ... 42; v15: 14 ... 42; v11")
json.dump(h, open("out47/churn_45d_history.ipynb", "w"), indent=1)
import shutil; shutil.copy("out46/churn_45d_checks.ipynb", "out47/churn_45d_checks.ipynb"); print("built out47")
