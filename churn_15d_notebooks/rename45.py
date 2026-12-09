"""out16 (v15, churn_15d_* names) -> out45 (same code, churn_45d_* names, new folder + experiments)."""
import json, os, re
SRC, DST = "out16", "out45"; os.makedirs(DST, exist_ok=True)
OLDF, NEWF = "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d", "/Users/shyamu.yadav@furlenco.com/churn modeling/churn_45d"
NAMES = ["model", "checks", "history", "oot_test"]
def sub1(s, old, new, cnt=1):
    assert s.count(old) == cnt, f"expected {cnt} x {old[:60]!r}, found {s.count(old)}"; return s.replace(old, new)
for n in NAMES:
    nb = json.load(open(f"{SRC}/churn_15d_{n}.ipynb"))
    for i, c in enumerate(nb["cells"]):
        s = "".join(c["source"]); t = s
        if n == "history" and i == 2:            # the change log keeps the names of the time (notebooks were churn_15d_* up to v14.1)
            c["source"] = s.splitlines(keepends=True); continue
        for a in ["model", "checks", "history", "oot_test"]:
            t = t.replace(f"churn_15d_{a}", f"churn_45d_{a}")
        t = t.replace(f"{OLDF}/churn_15d_oot_experiment", f"{NEWF}/churn_45d_oot_experiment").replace(f"{OLDF}/churn_15d_experiment", f"{NEWF}/churn_45d_experiment")
        t = t.replace("churn_15d_oot_experiment", "churn_45d_oot_experiment").replace("churn_15d_experiment", "churn_45d_experiment")
        c["source"] = t.splitlines(keepends=True)
    def cell(i): return "".join(nb["cells"][i]["source"])
    def put(i, s): nb["cells"][i]["source"] = s.splitlines(keepends=True)
    if n == "model":
        put(0, sub1(cell(0), "# churn_45d_model: the churn model (run this notebook).", "# churn_45d_model: the churn model for a strict 45-day target (run this notebook; called churn_15d_model up to v14.1)."))
    if n == "oot_test":
        s = cell(0); assert "churn_45d_model" in s
        put(0, s.replace("**Built from `churn_45d_model` v14 on 03-Dec-2026**", "**Built from `churn_45d_model` v15 on 09-Dec-2026**"))
    if n == "history":
        put(1, sub1(cell(1), 'MLFLOW_EXPERIMENT = f"{NEWF}/churn_45d_experiment"'.replace("{NEWF}", NEWF), f'MLFLOW_EXPERIMENT = "{NEWF}/churn_45d_experiment"\nLEGACY_EXPERIMENT = "{OLDF}/churn_15d_experiment"      # runs up to v14.1: 15-day window, 90-day horizon (kept as it was)')
            if False else cell(1))
        s = cell(1)
        s = sub1(s, f'MLFLOW_EXPERIMENT = "{NEWF}/churn_45d_experiment"\nruns = mlflow.search_runs(experiment_names=[MLFLOW_EXPERIMENT], order_by=["attributes.start_time ASC"])',
                 f'MLFLOW_EXPERIMENT = "{NEWF}/churn_45d_experiment"\nLEGACY_EXPERIMENT = "{OLDF}/churn_15d_experiment"      # runs up to v14.1: 15-day window, 90-day horizon (kept as it was)\n'
                 'frames = []\nfor exp_ in [LEGACY_EXPERIMENT, MLFLOW_EXPERIMENT]:            # old runs first, then the 45-day runs\n'
                 '    try:\n        frames.append(mlflow.search_runs(experiment_names=[exp_], order_by=["attributes.start_time ASC"]))\n'
                 '    except Exception as err_:\n        print(f"(no runs read from {exp_}: {type(err_).__name__})")\n'
                 'runs = pd.concat([f_ for f_ in frames if len(f_)], ignore_index=True)')
        s = sub1(s, 'import mlflow\nimport matplotlib.pyplot as plt', 'import mlflow\nimport pandas as pd\nimport matplotlib.pyplot as plt')
        s = sub1(s, 'cols = ["tags.mlflow.runName", "tags.window_days", "tags.change",', 'cols = ["tags.mlflow.runName", "tags.window_days", "tags.churn_days", "tags.change",')
        s = sub1(s, 'if "tags.window_days" not in runs: runs["tags.window_days"] = None\nruns["tags.window_days"] = runs["tags.window_days"].fillna("15")      # runs before v15 had a 15-day window',
                 'for t_, d_ in [("tags.window_days", "15"), ("tags.churn_days", "90")]:           # runs before v15: 15-day window, 90-day horizon\n    if t_ not in runs: runs[t_] = None\n    runs[t_] = runs[t_].fillna(d_)')
        s = sub1(s, 'print(f"{len(SCORES)} runs in {MLFLOW_EXPERIMENT}")', 'print(f"{len(SCORES)} runs: {len(runs[runs[\'tags.churn_days\'] == \'90\'])} from {LEGACY_EXPERIMENT} (15-day window, 90-day horizon) + the rest from {MLFLOW_EXPERIMENT}")')
        s = sub1(s, "open churn_45d_experiment,\n#    click a run, then Artifacts", "open churn_45d_experiment (or churn_15d_experiment for runs up to v14.1),\n#    click a run, then Artifacts")
        put(1, s)
        s = cell(0); put(0, sub1(s, "of `churn_45d_model`, with the window of each run (15 days up to v14.1, 7 from v15), and a chart.",
            "of `churn_45d_model` (and, for runs up to v14.1, `churn_15d_model`), with the window and horizon of each run (15-day window and 90-day horizon up to v14.1; 7-day window and 45-day horizon from v15), and a chart."))
        s = cell(2); assert "| v15 | 09-Dec |" in s
        put(2, s.replace("**Scores are NOT comparable with the 15-day / 90-day runs**", "**Notebooks, folder and MLflow experiments renamed `churn_15d_*` -> `churn_45d_*` (new folder `churn_45d`; the 15-day runs stay in `churn_15d_experiment` and are read by the scores table above).** **Scores are NOT comparable with the 15-day / 90-day runs**"))
    json.dump(nb, open(f"{DST}/churn_45d_{n}.ipynb", "w"), indent=1)
# remaining old names (should only be history-log rows, git paths and the legacy experiment)
for n in NAMES:
    nb = json.load(open(f"{DST}/churn_45d_{n}.ipynb")); left = []
    for i, c in enumerate(nb["cells"]):
        for l in "".join(c["source"]).split("\n"):
            if "churn_15d" in l: left.append((i, l.strip()[:150]))
    print(n, "lines still mentioning churn_15d:", len(left)); [print("   ", x) for x in left[:12] if n != "history"]
