import json, os, shutil
os.makedirs("out48", exist_ok=True)
def load(d, n): return json.load(open(f"{d}/churn_45d_{n}.ipynb"))
def rep(nb, i, old, new, count=1):
    s = "".join(nb["cells"][i]["source"]); assert s.count(old) == count, (i, old[:60], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
CH = ("v18: scoring starts on day 3 and repeats every 7 days: SCORING_DAYS 1, 8, ... 43 -> 3, 10, 17, 24, 31, 38 (FIRST_SCORING_DAY 1 -> 3). The last window, day 38, covers days 38-44, so requests on days 0-2 and on day 45 fall in no window "
      "(July: 17 + 13 of 570 leavers). Same 45-day horizon, 7-day window, features, models and ALERT_SHARE_BY_DAY setting. Scores are not comparable with v15 - v17 (different rows and churners; the day 3 row has little history).")
m = load("out47", "model")
rep(m, 1, 'VERSION = "v17"', 'VERSION = "v18"')
s = "".join(m["cells"][1]["source"]); a = s.index('CHANGE = ('); b = s.index('\n\n', a); m["cells"][1]["source"] = (s[:a] + 'CHANGE = ("' + CH + '")' + s[b:]).splitlines(True)
rep(m, 1, "FIRST_SCORING_DAY = 1           # first weekly score (7 in v16, 14 in v15). The early rows (day 1, 8) have little history, so they are weak; see ALERT_SHARE_BY_DAY\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 1, 8, 15, 22, 29, 36, 43 (v16: 7 .. 42; v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)",
    "FIRST_SCORING_DAY = 3           # first weekly score (1 in v17, 7 in v16, 14 in v15). The early rows (day 3, 10) have little history, so they are weak; see ALERT_SHARE_BY_DAY\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 3, 10, 17, 24, 31, 38 (v17: 1 .. 43; v16: 7 .. 42; v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)")
rep(m, 1, 'WINDOW_NOTE = (("windows tile', '_uncov = min(SCORING_DAYS) > 0 or max(SCORING_DAYS) + WINDOW - 1 < CHURN_DAYS\nWINDOW_NOTE = (("windows tile')
rep(m, 1, '+ (f"; the last window (day {max(SCORING_DAYS)}) is cut at day {CHURN_DAYS} = {CHURN_DAYS - max(SCORING_DAYS) + 1} days" if _cut else ""))',
    '+ (f"; the last window (day {max(SCORING_DAYS)}) is cut at day {CHURN_DAYS} = {CHURN_DAYS - max(SCORING_DAYS) + 1} days" if _cut else "")\n               + (f"; requests before day {min(SCORING_DAYS)} and after day {min(max(SCORING_DAYS) + WINDOW - 1, CHURN_DAYS)} are in no window (never scored)" if _uncov else ""))')
rep(m, 0, "(1, 8, 15, 22, 29, 36, 43 from v17; 7 ... 42 in v16;", "(3, 10, 17, 24, 31, 38 from v18; 1 ... 43 in v17; 7 ... 42 in v16;")
json.dump(m, open("out48/churn_45d_model.ipynb", "w"), indent=1)
o = load("out47", "oot_test")
rep(o, 1, 'VERSION = "v17"', 'VERSION = "v18"')
rep(o, 1, "TEST_SCORING_DAYS = [1, 8, 15, 22, 29, 36]                 # scoring days measured on the test months (first 6 weekly scores)",
    "TEST_SCORING_DAYS = [3, 10, 17, 24, 31, 38]                 # scoring days measured on the test months (all 6 weekly scores)")
rep(o, 1, "FIRST_SCORING_DAY = 1           # first weekly score (7 in v16, 14 in v15); keep equal to churn_45d_model\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 1, 8, 15, 22, 29, 36, 43",
    "FIRST_SCORING_DAY = 3           # first weekly score (1 in v17, 7 in v16, 14 in v15); keep equal to churn_45d_model\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 3, 10, 17, 24, 31, 38")
rep(o, 1, "test September joiners on scoring days 1-36", "test September joiners on scoring days 3-38")
rep(o, 0, "days 1, 8, 15, 22, 29, 36 after joining)", "days 3, 10, 17, 24, 31, 38 after joining)")
json.dump(o, open("out48/churn_45d_oot_test.ipynb", "w"), indent=1)
h = load("out47", "history")
t = "".join(h["cells"][2]["source"]); k = t.index("| v17 | 09-Dec |"); e = t.index("\n", k)
row = ("\n| v18 | 09-Dec | **Scoring starts on day 3 and repeats every 7 days** (`FIRST_SCORING_DAY` 1 -> 3): scoring days 3, 10, 17, 24, 31, 38 (last window covers days 38-44). Requests on days 0-2 and on day 45 fall in no window and are never scored (July: 17 + 13 of 570 leavers). July: 537 churners, 106,612 rows. "
       "Same features, models, 45-day horizon, 7-day window and `ALERT_SHARE_BY_DAY`. **Scores are NOT comparable with v15 - v17.** July-only local run: see the Google Doc 'July joiners ... day 3' | same models | see the MLflow run `v18 \\| 7-day window` | – | – | – | – |")
h["cells"][2]["source"] = (t[:e] + row + t[e:]).splitlines(True)
rep(h, 3, "**every week, on days 1, 8, 15, 22, 29, 36, 43** after joining (v17; v16: 7 ... 42;", "**every week, on days 3, 10, 17, 24, 31, 38** after joining (v18; v17: 1 ... 43; v16: 7 ... 42;")
json.dump(h, open("out48/churn_45d_history.ipynb", "w"), indent=1)
shutil.copy("out47/churn_45d_checks.ipynb", "out48/churn_45d_checks.ipynb"); print("built out48")
