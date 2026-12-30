import json, os, shutil
os.makedirs("out46", exist_ok=True)
def load(n): return json.load(open(f"out45/churn_45d_{n}.ipynb"))
def rep(nb, i, old, new, count=1):
    s = "".join(nb["cells"][i]["source"]); assert s.count(old) == count, (i, old[:50], s.count(old)); s = s.replace(old, new)
    nb["cells"][i]["source"] = s.splitlines(True)
CH = ("v16: scoring starts on day 7 instead of day 14. SCORING_DAYS 14, 21, 28, 35, 42 -> 7, 14, 21, 28, 35, 42 (7 = first week; customers who ask to leave on days 7-13 are now scored and counted as churners). "
      "Same 45-day horizon and 7-day window. Scores are not comparable with v15 (more rows, more churners, the day-7 row has little history).")
m = load("model")
rep(m, 1, 'VERSION = "v15"', 'VERSION = "v16"')
s = "".join(m["cells"][1]["source"]); a = s.index('CHANGE = ('); b = s.index('\n\n', a); m["cells"][1]["source"] = (s[:a] + 'CHANGE = ("' + CH + '")' + s[b:]).splitlines(True)
rep(m, 1, "SCORING_DAYS = list(range(14, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 14, 21, 28, 35, 42 (up to v14.1: 14 .. 84, horizon 90)",
    "FIRST_SCORING_DAY = 7           # first weekly score (14 up to v15). Day 7 catches customers who leave in week 2, but the row has little history\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 7, 14, 21, 28, 35, 42 (v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)")
rep(m, 0, "(14, 21, 28, 35, 42 from v15; 14 ... 84 up to v14.1)", "(7, 14, 21, 28, 35, 42 from v16; 14 ... 42 in v15; 14 ... 84 up to v14.1)")
rep(m, 11, "minus those who decided on days 0-14)", "minus those who decided before day {min(SCORING_DAYS)})")
json.dump(m, open("out46/churn_45d_model.ipynb", "w"), indent=1)
o = load("oot_test"); print("oot VERSION cell:", [l for l in "".join(o["cells"][1]["source"]).split("\n") if "VERSION" in l][:2])
rep(o, 1, "TEST_SCORING_DAYS = [14, 21, 28, 35]                 # scoring days measured on the test months (first 4 weekly scores)",
    "TEST_SCORING_DAYS = [7, 14, 21, 28, 35]                 # scoring days measured on the test months (first 5 weekly scores)")
rep(o, 1, "SCORING_DAYS = list(range(14, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 14, 21, 28, 35, 42 (up to v14.1: 14 .. 84)",
    "FIRST_SCORING_DAY = 7           # first weekly score (14 up to v15); keep equal to churn_45d_model\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 7, 14, 21, 28, 35, 42 (v15: 14 .. 42)")
rep(o, 1, "test September joiners on scoring days 14-35", "test September joiners on scoring days 7-35")
rep(o, 0, "days 14, 21, 28, 35 after joining)", "days 7, 14, 21, 28, 35 after joining)")
rep(o, 11, "minus those who decided on days 0-14)", "minus those who decided before day {min(SCORING_DAYS)})")
json.dump(o, open("out46/churn_45d_oot_test.ipynb", "w"), indent=1)
h = load("history")
t = "".join(h["cells"][2]["source"]); k = t.index("| v15 | 09-Dec |"); e = t.index("\n", k)
row = ("\n| v16 | 09-Dec | **Scoring starts on day 7** (`FIRST_SCORING_DAY` 14 -> 7): weekly scoring days 7, 14, 21, 28, 35, 42. Customers who ask to leave on days 7-13 are now scored and counted as churners (July: 462 -> 506 churners, 88,402 -> 106,311 rows). "
       "Same 45-day horizon, 7-day window, features and models. **Scores are NOT comparable with v15** (more rows, more churners, a day-7 row with little history). July-only local run: logistic regression PR-AUC 0.075 (v15 0.080), riskiest 2%: precision 7.4%, recall 31.1% | same models | see the MLflow run `v16 \\| 7-day window` | – | – | – | – |")
h["cells"][2]["source"] = (t[:e] + row + t[e:]).splitlines(True)
rep(h, 3, "**every week, on days 14, 21, 28, 35, 42** after joining (v15; v11", "**every week, on days 7, 14, 21, 28, 35, 42** after joining (v16; v15: 14 ... 42; v11")
json.dump(h, open("out46/churn_45d_history.ipynb", "w"), indent=1)
shutil.copy("out45/churn_45d_checks.ipynb", "out46/churn_45d_checks.ipynb"); print("built out46")
