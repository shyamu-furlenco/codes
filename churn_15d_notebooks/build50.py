import json, os, shutil
os.makedirs("out50", exist_ok=True)
def load(n): return json.load(open(f"out49/churn_45d_{n}.ipynb"))
def src(nb,i): return "".join(nb["cells"][i]["source"])
def rep(nb, i, old, new, count=1):
    s = src(nb,i); assert s.count(old) == count, (i, old[:70], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
CH = ("v19: the window of the LAST scoring day now runs to day CHURN_DAYS (LAST_WINDOW_TO_HORIZON = True): day 38 covers days 38-45 (8 days) "
      "instead of 38-44, so customers who ask to return on day 45 are scored (July: 13 more leavers). Same scoring days 3, 10, 17, 24, 31, 38, "
      "45-day horizon, 7-day window on the other days, features and models. July only.")
HELPER = ('def window_end_of(S_):\n'
          '    """Last day of the label window for scoring day(s) S_: S_ .. S_+WINDOW-1, cut at day CHURN_DAYS. With LAST_WINDOW_TO_HORIZON (v19)\n'
          '    the last scoring day runs to day CHURN_DAYS, so requests after its normal window (day 45) are not left out."""\n'
          '    S_ = np.asarray(S_)\n'
          '    end_ = np.minimum(S_ + WINDOW - 1, CHURN_DAYS)\n'
          '    return np.where(globals().get("LAST_WINDOW_TO_HORIZON", False) & (S_ == max(SCORING_DAYS)), CHURN_DAYS, end_)\n\n')
OLD_W = 'grid["window_end"] = np.minimum(grid["S"] + WINDOW - 1, CHURN_DAYS)                # days S..S+WINDOW-1, cut at day CHURN_DAYS (strict horizon)'
NEW_W = 'grid["window_end"] = window_end_of(grid["S"])     # days S..S+WINDOW-1, cut at day CHURN_DAYS; the last scoring day runs to CHURN_DAYS (v19)'
OLD_C = 'ok_window = bool((FEATURE_TABLE["window_end"] - FEATURE_TABLE["scoring_day"] == np.minimum(WINDOW - 1, CHURN_DAYS - FEATURE_TABLE["scoring_day"])).all())'
NEW_C = 'ok_window = bool((FEATURE_TABLE["window_end"].to_numpy() == window_end_of(FEATURE_TABLE["scoring_day"])).all())   # v19: last scoring day runs to CHURN_DAYS'
SET = 'LAST_WINDOW_TO_HORIZON = True   # v19: the window of the last scoring day runs to day CHURN_DAYS (day 38: days 38-45), so day-45 requests are scored\n'
def patch(nb, oot=False):
    s = src(nb,1); i = s.index("SCORING_DAYS = list("); j = s.index("\n", i) + 1
    nb["cells"][1]["source"] = (s[:j] + SET + s[j:]).splitlines(True)
    rep(nb, 1, 'VERSION = "v18"', 'VERSION = "v19"')
    s11 = src(nb, 11); k = s11.index(OLD_W); ls = s11.rfind("\n", 0, k) + 1
    nb["cells"][11]["source"] = (s11[:ls] + HELPER + s11[ls:]).splitlines(True)
    rep(nb, 11, OLD_W, NEW_W)
    rep(nb, 14, OLD_C, NEW_C)
    rep(nb, 14, '"window = scoring day .. min(scoring day + {WINDOW - 1}, day {CHURN_DAYS})"', '"window = scoring day .. min(scoring day + {WINDOW - 1}, day {CHURN_DAYS}); last scoring day .. day {CHURN_DAYS} when LAST_WINDOW_TO_HORIZON"') if '"window = scoring day .. min(scoring day + {WINDOW - 1}, day {CHURN_DAYS})"' in src(nb,14) else None
m = load("model")
s = src(m,1); a = s.index('CHANGE = ('); b = s.index('\n\n', a); m["cells"][1]["source"] = (s[:a] + 'CHANGE = ("' + CH + '")' + s[b:]).splitlines(True)
patch(m)
rep(m, 1, '_uncov = min(SCORING_DAYS) > 0 or max(SCORING_DAYS) + WINDOW - 1 < CHURN_DAYS', '_uncov = min(SCORING_DAYS) > 0 or (max(SCORING_DAYS) + WINDOW - 1 < CHURN_DAYS and not LAST_WINDOW_TO_HORIZON)')
rep(m, 1, ' and after day {min(max(SCORING_DAYS) + WINDOW - 1, CHURN_DAYS)} are in no window', "{'' if LAST_WINDOW_TO_HORIZON else ' and after day ' + str(min(max(SCORING_DAYS) + WINDOW - 1, CHURN_DAYS))} are in no window")
rep(m, 16, 'hit_["decision_day_n"] <= np.minimum(hit_["scoring_day"] + WINDOW - 1, CHURN_DAYS))]', 'hit_["decision_day_n"] <= window_end_of(hit_["scoring_day"]))]')
json.dump(m, open("out50/churn_45d_model.ipynb", "w"), indent=1)
o = load("oot_test"); patch(o, oot=True); json.dump(o, open("out50/churn_45d_oot_test.ipynb", "w"), indent=1)
h = load("history"); t = src(h,2); k = t.index("| v18 | 09-Dec |"); e = t.index("\n", k)
row = ("\n| v19 | 14-Dec | **Last window runs to day 45** (`LAST_WINDOW_TO_HORIZON = True`): day 38 now covers days 38-45 (8 days), so customers who ask to return on day 45 are "
       "scored and counted (July: 13 more leavers). Same scoring days, features and models; July only. Also tested 14-Dec, not added: category weights, "
       "SMS lifecycle events, help/address/renewal/ticket pages (fail the 12-fold test on the 7-day target); checkout tenure is always 1 month | same models | see the MLflow run `v19 \\| 7-day window` | – | – | – | – |")
h["cells"][2]["source"] = (t[:e] + row + t[e:]).splitlines(True)
json.dump(h, open("out50/churn_45d_history.ipynb", "w"), indent=1)
shutil.copy("out49/churn_45d_checks.ipynb", "out50/churn_45d_checks.ipynb"); print("built out50")
