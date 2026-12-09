"""v15: churn window 15 -> 7 days. live7/ (v14.1 as exported from Databricks) -> out16/. Every replacement asserts it found its target."""
import json, os, re, sys

SRC, DST = "live7", "out16"
os.makedirs(DST, exist_ok=True)
NAMES = {"model": "model.ipynb", "checks": "churn_15d_checks.ipynb", "history": "churn_15d_history.ipynb", "oot": "churn_15d_oot_test.ipynb"}
OUTN = {"model": "churn_15d_model.ipynb", "checks": "churn_15d_checks.ipynb", "history": "churn_15d_history.ipynb", "oot": "churn_15d_oot_test.ipynb"}
NB = {k: json.load(open(f"{SRC}/{v}")) for k, v in NAMES.items()}
LOG = []


def get(nb, i): return "".join(NB[nb]["cells"][i]["source"])
def put(nb, i, s): NB[nb]["cells"][i]["source"] = s.splitlines(keepends=True)


def sub(nb, i, old, new, count=1):
    s = get(nb, i)
    assert s.count(old) == count, f"{nb} cell {i}: expected {count} x {old[:70]!r}, found {s.count(old)}"
    put(nb, i, s.replace(old, new)); LOG.append((nb, i, old[:60].replace("\n", " ")))


# ------------------------------------------------------------------ 0. label column name: churn_next15 -> churn_next (all notebooks)
for nb in NB:
    n = 0
    for i, c in enumerate(NB[nb]["cells"]):
        s = "".join(c["source"])
        if "churn_next15" in s:
            n += s.count("churn_next15"); put(nb, i, s.replace("churn_next15", "churn_next"))
    print(f"{nb}: churn_next15 -> churn_next x{n}")

NEW_CHANGE = ("v15: strict 45-day churn target. A customer is a churner only if the churning request falls within 45 days of joining (CHURN_DAYS 90 -> 45); "
              "requests on days 46-90 now count as not churned. Scoring days weekly 14-42 (was 14-84); churn window WINDOW 15 -> 7 days, the last window is cut at day 45 "
              "(day 42 covers 42-45). Label column renamed churn_next15 -> churn_next. Alert simulation call budget 10% per window. MLflow runs carry window_days and "
              "churn_days; the previous-run row check compares only runs with the same window and horizon. Scores are NOT comparable with the 15-day / 90-day runs "
              "(v14.1 and earlier): fewer rows, no lock-in-end days, lower base rate.")

# ------------------------------------------------------------------ 1. model notebook
m = "model"
sub(m, 0, "# churn_15d_model: the 15-day churn model (run this notebook)",
    "# churn_15d_model: the churn model (run this notebook). The window is set in Settings (`WINDOW`): 7 days from v15, 15 days up to v14.1")
sub(m, 0, "leave in the **next 15 days**? Every customer", "leave in the **next `WINDOW` days**? Every customer")
sub(m, 0, "on days 14, 21, ... 84 after joining (`SCORING_DAYS`).",
    "on the days in `SCORING_DAYS` (14, 21, 28, 35, 42 from v15; 14 ... 84 up to v14.1). A customer counts as a churner only if the request falls within `CHURN_DAYS` days of joining (45 from v15, 90 up to v14.1).")
sub(m, 0, "(`churn_15d_experiment` in this folder: 15 numbers per run from v14, open it to sort and compare).",
    "(`churn_15d_experiment` in this folder: 15 numbers per run from v14, open it to sort and compare; each run carries a `window_days` tag, "
    "and runs with different windows are not comparable).")

sub(m, 1, 'VERSION = "v14.1"', 'VERSION = "v15"')
s = get(m, 1); i0 = s.index("CHANGE = ("); i1 = s.index("\n", s.index('")', i0))
put(m, 1, s[:i0] + "CHANGE = (" + json.dumps(NEW_CHANGE) + ")" + s[i1:])
sub(m, 1, "WINDOW = 15                     # churn request on days S .. S+14 after the scoring day S",
    "WINDOW = 7                      # churn request on days S .. S+6 after the scoring day S (15 up to v14.1). 7 = the gap between scoring days, so windows tile the grid")
sub(m, 1, "LABEL_BUFFER_DAYS = 6          # a label counts only 30 days after its window (pickups show up late)",
    "LABEL_BUFFER_DAYS = 6          # a label counts only 6 days after its window (median 6 days from the return request to the pickup)")
sub(m, 1, "SCORING_DAYS = list(range(14, 85, 7))  # days after joining on which every customer is scored: 14, 21, ... 84 (up to v10.1: 15, 30, 45, 60, 75)",
    "CHURN_DAYS = 45                 # STRICT target: churner = the churning request falls on day 0..CHURN_DAYS after joining (90 up to v14.1); later requests count as not churned\n"
    "SCORING_DAYS = list(range(14, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 14, 21, 28, 35, 42 (up to v14.1: 14 .. 84, horizon 90)")
sub(m, 1, "assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES)",
    "assert 1 <= WINDOW <= CHURN_DAYS <= 90, \"WINDOW must be between 1 and CHURN_DAYS (at most 90)\"\n"
    "assert SCORING_DAYS == sorted(set(SCORING_DAYS)) and min(SCORING_DAYS) >= 1 and max(SCORING_DAYS) < CHURN_DAYS, \"SCORING_DAYS must be unique, sorted and before day CHURN_DAYS\"\n"
    "_gaps = [b_ - a_ for a_, b_ in zip(SCORING_DAYS, SCORING_DAYS[1:])]\n"
    "_cut = max(SCORING_DAYS) + WINDOW - 1 > CHURN_DAYS\n"
    "WINDOW_NOTE = ((\"windows tile the scoring days exactly (no gap, no overlap)\" if all(g_ == WINDOW for g_ in _gaps) else\n"
    "                f\"windows OVERLAP (a churner can sit in 2 rows): gaps {sorted(set(_gaps))}\" if WINDOW > max(_gaps) else\n"
    "                f\"windows leave GAPS between scoring days (requests on some days are in no window): gaps {sorted(set(_gaps))}\")\n"
    "               + (f\"; the last window (day {max(SCORING_DAYS)}) is cut at day {CHURN_DAYS} = {CHURN_DAYS - max(SCORING_DAYS) + 1} days\" if _cut else \"\"))\n"
    "assert set(CURRENT_BLOCKS) <= set(ALL_BLOCK_NAMES)")
sub(m, 1, "| window {WINDOW} days | label wait {LABEL_BUFFER_DAYS} days | log to MLflow: {LOG_RUN}\")",
    "| window {WINDOW} days ({WINDOW_NOTE}) | label wait {LABEL_BUFFER_DAYS} days | log to MLflow: {LOG_RUN}\")")

sub(m, 3, "their outcome within 90 days, and who is measured", "their outcome within CHURN_DAYS days, and who is measured")
sub(m, 3, "#    churned    = placed the return request behind their first FULL pickup within 90 days of joining",
    "#    churned    = placed the return request behind their first FULL pickup within CHURN_DAYS days of joining (CHURN_DAYS is in Settings: 45 from v15, 90 up to v14.1)")
sub(m, 3, "CHURN_DAYS = 90\n", "# CHURN_DAYS (the churn horizon, strictly) comes from the Settings cell\n")
sub(m, 3, 'OUTCOMES = ["churned within 90 days", "not churned"]', 'OUTCOMES = [f"churned within {CHURN_DAYS} days", "not churned"]')
sub(m, 4, '"customers by deepest step (days 0-90)"', 'f"customers by deepest step (days 0-{CHURN_DAYS})"')
sub(m, 6, "Churn in the next 15 days is 1.3% on\n#              day 15 and 7.8% on day 75.",
    "With the 15-day window (v14) churn in the\n#              next window was 1.3% on day 15 and 7.8% on day 75 (current window: see the churn % per scoring day printed by the feature-table cell).")
sub(m, 9, "return, so no 15-day churn)", "return, so no churn in the window)")
sub(m, 11, "#    label    : churn_next = the churning request (behind the first FULL pickup) falls on days S..S+14: 15 days on every\n"
           "#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days)",
    "#    label    : churn_next = the churning request (behind the first FULL pickup) falls on days S..S+WINDOW-1: WINDOW days on every\n"
    "#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days). WINDOW = 15 up to v14.1, 7 from v15")
sub(m, 11, "# WINDOW (15 days) and LABEL_BUFFER_DAYS (30 days) come from the Settings cell", "# WINDOW and LABEL_BUFFER_DAYS come from the Settings cell")
sub(m, 11, 'grid["window_end"] = grid["S"] + WINDOW - 1                                  # days S..S+14 on every scoring day (v9)',
    'grid["window_end"] = np.minimum(grid["S"] + WINDOW - 1, CHURN_DAYS)                # days S..S+WINDOW-1, cut at day CHURN_DAYS (strict horizon)')
sub(m, 14, 'ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == WINDOW - 1).all())',
    'ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == np.minimum(WINDOW - 1, CHURN_DAYS - FEATURE_TABLE["scoring_day"])).all())')
sub(m, 14, 'check(f"4 Label window is {WINDOW} days on every row", ok_window, f"window = scoring day .. scoring day + {WINDOW - 1}")',
    'check(f"4 Label window is {WINDOW} days on every row (cut at day {CHURN_DAYS})", ok_window, f"window = scoring day .. min(scoring day + {WINDOW - 1}, day {CHURN_DAYS})")')
sub(m, 16, '(hit_["decision_day_n"] <= hit_["scoring_day"] + WINDOW - 1)', '(hit_["decision_day_n"] <= np.minimum(hit_["scoring_day"] + WINDOW - 1, CHURN_DAYS))')

# sanity checks: churn-rate band scales with the window; the previous-run row check only looks at runs with the same window
sub(m, 14, "#    12 churn rates    churn per scoring day between 0.5% and 15%                                      (warning only)",
    "#    12 churn rates    churn per scoring day between 0.5% and 15% of a 15-day window, scaled to WINDOW   (warning only)")
sub(m, 14, 'check("12 Churn rate per scoring day is plausible", bool(rates.between(0.005, 0.15).all()),',
    'check("12 Churn rate per scoring day is plausible", bool(rates.between(0.005 * WINDOW / 15, 0.15 * WINDOW / 15).all()),')
sub(m, 14, "        same_cohort = logged[logged.get(\"tags.cohort\", pd.Series(COHORT_TAG, index=logged.index)) == COHORT_TAG]\n",
    "        same_cohort = logged[logged.get(\"tags.cohort\", pd.Series(COHORT_TAG, index=logged.index)) == COHORT_TAG]\n"
    "        win_runs = same_cohort.get(\"params.window_days\", pd.Series(\"15\", index=same_cohort.index)).fillna(\"15\")      # runs before v15 had a 15-day window\n"
    "        hor_runs = same_cohort.get(\"params.churn_days\", pd.Series(\"90\", index=same_cohort.index)).fillna(\"90\")     # runs before v15 had a 90-day horizon\n"
    "        same_cohort = same_cohort[(win_runs.astype(str) == str(WINDOW)) & (hor_runs.astype(str) == str(CHURN_DAYS))]\n")
sub(m, 14, '"no earlier logged run of this cohort"', 'f"no earlier logged run of this cohort with a {WINDOW}-day window and a {CHURN_DAYS}-day horizon"')

# results: text + alert simulation
sub(m, 15, "flagging the riskiest 10% per 15 days (4.7% per week).",
    "flagging the riskiest 10% of the rows per window of WINDOW days (10% per week with a 7-day window; it was 4.7% per week with 15 days).")
sub(m, 15, '"alerted with >= 7 days notice" is the share of churners the team could still reach a week ahead.',
    '"alerted with >= N days notice" (N = half the window, 7 for a 15-day window, 4 for a 7-day window) is the share of churners the team could still reach that far ahead.')
sub(m, 16, "#    scoring days (10% per 15 days, 4.7% per 7 days), so different scoring grids make about the same number of calls.\n"
           "#    churners counted: request on days 15-90 whose 15-day window is final; alerted = flagged on a scoring day S with\n"
           "#    S <= request day <= S + 14; notice = request day minus the FIRST such flag",
    "#    scoring days (10% per WINDOW days: 10% per week with a 7-day window), so different scoring grids make about the same number of calls.\n"
    "#    churners counted: request on days min(SCORING_DAYS)..90 whose window is final; alerted = flagged on a scoring day S with\n"
    "#    S <= request day <= S + WINDOW - 1; notice = request day minus the FIRST such flag (at most WINDOW - 1 days)")
sub(m, 16, "if len(set(sday)) > 1 else 15.0\nALERT_SHARE = 0.10 * gap_ / 15",
    "if len(set(sday)) > 1 else float(WINDOW)\nALERT_SHARE = 0.10 * gap_ / WINDOW\nEARLY_NOTICE = 7 if WINDOW >= 15 else (WINDOW + 1) // 2      # \"early\" = at least half the window ahead")
sub(m, 16, 'ch_["decision_day_n"].between(15, CHURN_DAYS)', 'ch_["decision_day_n"].between(min(SCORING_DAYS), CHURN_DAYS)')
sub(m, 16, '"alerted with >= 7 days notice %": round(100 * (notice >= 7).sum() / n_ch, 1),',
    'f"alerted with >= {EARLY_NOTICE} days notice %": round(100 * (notice >= EARLY_NOTICE).sum() / n_ch, 1),')
sub(m, 17, "(1 = churning request in the next 15 days)", "(1 = churning request in the next WINDOW days)")

# MLflow: window as run-name part, tag and parameter
sub(m, 18, '#    one run per run of this notebook, named "<VERSION> | data to <date>"; tags: version, change, cohort',
    '#    one run per run of this notebook, named "<VERSION> | <WINDOW>-day window | data to <date>"; tags: version, change, cohort, window_days')
sub(m, 18, 'with mlflow.start_run(run_name=f"{VERSION} | data to {DATA_END:%d-%b-%Y}") as ml_run:',
    'RUN_NAME = f"{VERSION} | {WINDOW}-day window | data to {DATA_END:%d-%b-%Y}"\n        with mlflow.start_run(run_name=RUN_NAME) as ml_run:')
sub(m, 18, 'mlflow.set_tags({"version": VERSION, "change": CHANGE, "cohort": COHORT_TAG})',
    'mlflow.set_tags({"version": VERSION, "change": CHANGE, "cohort": COHORT_TAG, "window_days": str(WINDOW), "churn_days": str(CHURN_DAYS)})')
sub(m, 18, '"reference": REFERENCE_NAME, "final_rows": len(data), "churners": int(y.sum())})',
    '"reference": REFERENCE_NAME, "final_rows": len(data), "churners": int(y.sum()),\n'
    '                               "window_days": WINDOW, "churn_days": CHURN_DAYS, "label_buffer_days": LABEL_BUFFER_DAYS,\n'
    '                               "scoring_days": ", ".join(str(s_) for s_ in SCORING_DAYS)})')
sub(m, 18, "print(f\"MLflow: '{VERSION} | data to {DATA_END:%d-%b-%Y}' logged to", "print(f\"MLflow: '{RUN_NAME}' logged to")

# ------------------------------------------------------------------ 2. out-of-time notebook (a copy of the model code; same edits)
o = "oot"
sub(o, 0, "(30 days after its 15-day window)", "(LABEL_BUFFER_DAYS after the end of its window)")
sub(o, 1, 'VERSION = "v14"', 'VERSION = "v15"')
sub(o, 1, "WINDOW = 15                     # churn request on days S .. S+14 after the scoring day S",
    "WINDOW = 7                      # churn request on days S .. S+6 after the scoring day S (15 up to v14.1); same as churn_15d_model")
sub(o, 1, "LABEL_BUFFER_DAYS = 30          # a label counts only 30 days after its window (pickups show up late)",
    "LABEL_BUFFER_DAYS = 6          # a label counts only 6 days after its window (same as churn_15d_model since v14.1)")
sub(o, 1, "SCORING_DAYS = list(range(14, 85, 7))  # days after joining on which every customer is scored: 14, 21, ... 84 (up to v10.1: 15, 30, 45, 60, 75)",
    "CHURN_DAYS = 45                 # STRICT target: churner = the churning request falls on day 0..CHURN_DAYS after joining (90 up to v14.1); same as churn_15d_model\n"
    "SCORING_DAYS = list(range(14, CHURN_DAYS - 2, 7))  # days after joining on which every customer is scored: 14, 21, 28, 35, 42 (up to v14.1: 14 .. 84)")
sub(o, 1, "assert set(TEST_SCORING_DAYS) <= set(SCORING_DAYS)",
    "assert 1 <= WINDOW <= CHURN_DAYS <= 90, \"WINDOW must be between 1 and CHURN_DAYS (at most 90)\"\nassert max(SCORING_DAYS) < CHURN_DAYS, \"SCORING_DAYS must be before day CHURN_DAYS\"\nassert set(TEST_SCORING_DAYS) <= set(SCORING_DAYS)")
sub(o, 3, "their outcome within 90 days, and who is measured", "their outcome within CHURN_DAYS days, and who is measured")
sub(o, 3, "#    churned    = placed the return request behind their first FULL pickup within 90 days of joining",
    "#    churned    = placed the return request behind their first FULL pickup within CHURN_DAYS days of joining (CHURN_DAYS is in Settings: 45 from v15, 90 up to v14.1)")
sub(o, 3, "CHURN_DAYS = 90\n", "# CHURN_DAYS (the churn horizon, strictly) comes from the Settings cell\n")
sub(o, 3, 'OUTCOMES = ["churned within 90 days", "not churned"]', 'OUTCOMES = [f"churned within {CHURN_DAYS} days", "not churned"]')
sub(o, 4, '"customers by deepest step (days 0-90)"', 'f"customers by deepest step (days 0-{CHURN_DAYS})"')
sub(o, 11, 'grid["window_end"] = grid["S"] + WINDOW - 1                                  # days S..S+14 on every scoring day (v9)',
    'grid["window_end"] = np.minimum(grid["S"] + WINDOW - 1, CHURN_DAYS)                # days S..S+WINDOW-1, cut at day CHURN_DAYS (strict horizon)')
sub(o, 14, 'ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == WINDOW - 1).all())',
    'ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == np.minimum(WINDOW - 1, CHURN_DAYS - FEATURE_TABLE["scoring_day"])).all())')
sub(o, 14, 'check(f"4 Label window is {WINDOW} days on every row", ok_window, f"window = scoring day .. scoring day + {WINDOW - 1}")',
    'check(f"4 Label window is {WINDOW} days on every row (cut at day {CHURN_DAYS})", ok_window, f"window = scoring day .. min(scoring day + {WINDOW - 1}, day {CHURN_DAYS})")')
sub(o, 6, "Churn in the next 15 days is 1.3% on\n#              day 15 and 7.8% on day 75.",
    "With the 15-day window (v14) churn in the\n#              next window was 1.3% on day 15 and 7.8% on day 75 (current window: see the churn % per scoring day printed by the feature-table cell).")
sub(o, 9, "return, so no 15-day churn)", "return, so no churn in the window)")
sub(o, 11, "#    label    : churn_next = the churning request (behind the first FULL pickup) falls on days S..S+14: 15 days on every\n"
           "#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days)",
    "#    label    : churn_next = the churning request (behind the first FULL pickup) falls on days S..S+WINDOW-1: WINDOW days on every\n"
    "#               scoring day (v9; before, the S=75 window ran to day 90 = 16 days). WINDOW = 15 up to v14.1, 7 from v15")
sub(o, 11, "# WINDOW (15 days) and LABEL_BUFFER_DAYS (30 days) come from the Settings cell", "# WINDOW and LABEL_BUFFER_DAYS come from the Settings cell")
sub(o, 14, "#    12 churn rates    churn per scoring day between 0.5% and 15%                                      (warning only)",
    "#    12 churn rates    churn per scoring day between 0.5% and 15% of a 15-day window, scaled to WINDOW   (warning only)")
sub(o, 14, 'check("12 Churn rate per scoring day is plausible", bool(rates.between(0.005, 0.15).all()),',
    'check("12 Churn rate per scoring day is plausible", bool(rates.between(0.005 * WINDOW / 15, 0.15 * WINDOW / 15).all()),')
s14 = get(o, 14)
if 'same_cohort = logged[' in s14:                                           # the OOT copy of check 13 (reads its own experiment)
    sub(o, 14, "        same_cohort = logged[logged.get(\"tags.cohort\", pd.Series(COHORT_TAG, index=logged.index)) == COHORT_TAG]\n",
        "        same_cohort = logged[logged.get(\"tags.cohort\", pd.Series(COHORT_TAG, index=logged.index)) == COHORT_TAG]\n"
        "        win_runs = same_cohort.get(\"params.window_days\", pd.Series(\"15\", index=same_cohort.index)).fillna(\"15\")\n"
        "        hor_runs = same_cohort.get(\"params.churn_days\", pd.Series(\"90\", index=same_cohort.index)).fillna(\"90\")\n"
        "        same_cohort = same_cohort[(win_runs.astype(str) == str(WINDOW)) & (hor_runs.astype(str) == str(CHURN_DAYS))]\n")
sub(o, 17, 'RUN_NAME = (f"OOT {VERSION} | train', 'RUN_NAME = (f"OOT {VERSION} | {WINDOW}-day window | train')
sub(o, 17, '"train_months": ", ".join(TRAIN_MONTHS), "test_months": ", ".join(TEST_MONTHS)})',
    '"train_months": ", ".join(TRAIN_MONTHS), "test_months": ", ".join(TEST_MONTHS), "window_days": str(WINDOW), "churn_days": str(CHURN_DAYS)})')
sub(o, 17, '"train_rows": int(tr.sum()), "test_rows": int(te.sum()), "test_churners": int(y_oot[te].sum())})',
    '"train_rows": int(tr.sum()), "test_rows": int(te.sum()), "test_churners": int(y_oot[te].sum()),\n'
    '                               "window_days": WINDOW, "churn_days": CHURN_DAYS, "label_buffer_days": LABEL_BUFFER_DAYS})')

# ------------------------------------------------------------------ 3. checks notebook: label name (done above) + wording
k = "checks"
for i, c in enumerate(NB[k]["cells"]):
    s = "".join(c["source"]); t = s
    for a, b in [("churn in the next 15 days", "churn in the next window"), ("Churn in the next 15 days", "Churn in the next window"),
                 ("churning request in the next 15 days", "churning request in the next window"), ("churned in the next 15 days", "churned in the next window"),
                 ("15-day churn rate", "churn rate in the window"), ("in the next 15 days", "in the next window")]:
        t = t.replace(a, b)
    if t != s: put(k, i, t)
sub(k, 7, "Churn rises from 1% on day 15 to", "With the 15-day window (v14), churn rose from 1% on day 15 to")

# ------------------------------------------------------------------ 4. history notebook: scores table with the window, change-log row, dictionary
h = "history"
sub(h, 0, "(11 up to v13, 15 from v14) of `churn_15d_model`, and a chart.", "(11 up to v13, 15 from v14) of `churn_15d_model`, with the window of each run (15 days up to v14.1, 7 from v15), and a chart.")
sub(h, 1, 'cols = ["tags.mlflow.runName", "tags.change", "params.data_end", "params.best_model", "params.final_rows"] + metric_cols',
    'cols = ["tags.mlflow.runName", "tags.window_days", "tags.change", "params.data_end", "params.best_model", "params.final_rows"] + metric_cols\n'
    'if "tags.window_days" not in runs: runs["tags.window_days"] = None\nruns["tags.window_days"] = runs["tags.window_days"].fillna("15")      # runs before v15 had a 15-day window')
sub(h, 3, "will they place the request to leave in the **next 15 days**?", "will they place the request to leave in the **next `WINDOW` days** (15 up to v14.1, 7 from v15), counting only requests within `CHURN_DAYS` days of joining (90 up to v14.1, 45 from v15)?")
sub(h, 3, "* **Label `churn_next`:** 1 if the churning request (the one behind the first FULL pickup) falls on days S to S+14:\n  15 days on every scoring day. Windows don't overlap, so every churner is counted at most once.",
    "* **Label `churn_next`** (called `churn_next15` up to v14.1): 1 if the churning request (the one behind the first FULL pickup) falls on days S to S+WINDOW-1:\n"
    "  WINDOW days on every scoring day. With WINDOW = 7 and weekly scoring the windows tile the grid, so every churner is counted exactly once; with 15 days they overlapped.")
sub(h, 3, "**every week, on days 14, 21, ... 84** after joining (v11;", "**every week, on days 14, 21, 28, 35, 42** after joining (v15; v11 to v14.1: 14 ... 84;")
sub(h, 6, "| `churn_next` | **Label:** 1 if the customer places the churning request (the one behind their first FULL pickup) on days S..S+14 (15 days on every scoring day) |",
    "| `churn_next` | **Label:** 1 if the customer places the churning request (the one behind their first FULL pickup) on days S..S+WINDOW-1 (WINDOW days on every scoring day; 7 from v15, 15 up to v14.1, when it was called `churn_next15`) |")
s = get(h, 2); lines = s.split("\n")
idx = max(j for j, l in enumerate(lines) if l.startswith("| v13 |") or l.startswith("| test | 02-Dec | **Model settings re-tuned"))
row = ("| v15 | 09-Dec | **Strict 45-day churn target** (`CHURN_DAYS` 90 -> 45): a churner leaves within 45 days of joining; requests on days 46-90 count as not churned. **Churn window 15 -> 7 days** (`WINDOW`), "
       "weekly scoring days 14, 21, 28, 35, 42 (was 14-84), last window cut at day 45. Label column renamed `churn_next15` -> `churn_next`. Also: label wait 6 days (v14.1); alert-simulation call budget 10% per window; "
       "check 12 band scaled to the window; check 13 and MLflow carry `window_days` and `churn_days` and compare only runs with the same window and horizon. "
       "**Scores are NOT comparable with the 15-day / 90-day runs** (fewer rows, no lock-in-end days, lower base rate) | "
       "same models | see the MLflow run `v15 \\| 7-day window` | – | – | – | – |")
lines.insert(idx + 1, row); put(h, 2, "\n".join(lines))

# ------------------------------------------------------------------ write (outputs cleared: they belong to the old run)
for nb, fn in OUTN.items():
    for c in NB[nb]["cells"]:
        if c["cell_type"] == "code": c["outputs"] = []; c["execution_count"] = None
    json.dump(NB[nb], open(f"{DST}/{fn}", "w"), indent=1)
print(f"{len(LOG)} targeted replacements applied; written to {DST}/")
