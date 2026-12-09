import json, os, shutil
os.makedirs("out49", exist_ok=True)
def load(n): return json.load(open(f"out48/churn_45d_{n}.ipynb"))
def rep(nb, i, old, new, count=1):
    s = "".join(nb["cells"][i]["source"]); assert s.count(old) == count, (i, old[:60], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
m = load("model")
s = "".join(m["cells"][1]["source"]); i = s.index('ACQ_FROM, ACQ_TO ='); j = s.index('\n', i); print(s[i:j])
m["cells"][1]["source"] = (s[:i] + 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-07-31"          # JULY ONLY from v18 (train and test on July joiners, 4 folds by customer). Use "2026-08-31" as ACQ_TO to add August (v13 - v17 used July + August)' + s[j:]).splitlines(True)
rep(m, 1, 'Same 45-day horizon, 7-day window, features, models and ALERT_SHARE_BY_DAY setting.', 'Cohort is now JULY ONLY (ACQ_TO 2026-07-31; was July + August). Same 45-day horizon, 7-day window, features, models and ALERT_SHARE_BY_DAY setting.')
json.dump(m, open("out49/churn_45d_model.ipynb", "w"), indent=1)
h = load("history")
rep(h, 2, "July: 537 churners, 106,612 rows. ", "**Cohort is now July only** (`ACQ_TO` 2026-08-31 -> 2026-07-31): trained and tested on July joiners (4 folds by customer), no August data. July: 537 churners, 106,612 rows. ")
for n in ["checks", "oot_test"]: shutil.copy(f"out48/churn_45d_{n}.ipynb", f"out49/churn_45d_{n}.ipynb")
json.dump(h, open("out49/churn_45d_history.ipynb", "w"), indent=1); print("built out49")
