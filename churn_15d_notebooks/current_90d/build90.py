"""churn_90d (v1-90d): 90-day churn, checkpoints every 15 days, label = asks to return between the checkpoint and day 90, July only."""
import json, os
os.makedirs("out90", exist_ok=True)
def load(n): return json.load(open(f"out51/churn_45d_{n}.ipynb"))
def src(nb, i): return "".join(nb["cells"][i]["source"])
def idx(nb, key): return next(i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and key in "".join(c["source"]))
def rep(nb, key, old, new, count=1):
    i = idx(nb, key); s = src(nb, i); assert s.count(old) == count, (key, old[:90], s.count(old)); nb["cells"][i]["source"] = s.replace(old, new).splitlines(True)
def code_cell(text): return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text.splitlines(True)}
def rename(nb, code_only=False):
    for c in nb["cells"]:
        if code_only and c["cell_type"] != "code": continue
        c["source"] = "".join(c["source"]).replace("churn_45d", "churn_90d").splitlines(True)

CH = ("v1-90d: the 90-day churn model. A churner is a customer who asks to return everything within 90 days of joining (CHURN_DAYS = 90). "
      "Every customer still holding an item is scored on checkpoints 15, 30, 45, 60 and 75 after joining, and the label asks whether they "
      "ask to return between that checkpoint and day 90 (LABEL_TO_HORIZON = True). Trained and tested on July 2026 joiners only (4 folds by customer). "
      "New EARLY CATCH tables: how many churners are caught by each checkpoint and how many days before they asked. Features: churn_45d v20 without the order-system events block (product mix kept; strict test 17-Dec on the 90-day label).")
SET_BLOCK_OLD = 'FIRST_SCORING_DAY = 3           # first weekly score (1 in v17, 7 in v16, 14 in v15). The early rows (day 3, 10) have little history, so they are weak; see ALERT_SHARE_BY_DAY\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS - 1, 7))  # days after joining on which every customer is scored: 3, 10, 17, 24, 31, 38 (v17: 1 .. 43; v16: 7 .. 42; v15: 14 .. 42; up to v14.1: 14 .. 84, horizon 90)'
SET_BLOCK_NEW = 'FIRST_SCORING_DAY, CHECKPOINT_GAP = 15, 15   # checkpoints: every customer is scored on days 15, 30, 45, 60, 75 after joining\nSCORING_DAYS = list(range(FIRST_SCORING_DAY, CHURN_DAYS, CHECKPOINT_GAP))  # 15, 30, 45, 60, 75'

def common(nb):
    S1 = "#  1. SETTINGS"
    rep(nb, S1, 'CHURN_DAYS = 45 ', 'CHURN_DAYS = 90 ')
    rep(nb, S1, 'LABEL_TO_HORIZON = False ', 'LABEL_TO_HORIZON = True  ')
    i = idx(nb, S1); s = src(nb, i)
    a = s.index("FIRST_SCORING_DAY = "); b = s.index("\n", s.index("SCORING_DAYS = list(", a)) 
    nb["cells"][i]["source"] = (s[:a] + SET_BLOCK_NEW + s[b:]).splitlines(True)
    rep(nb, "#  3. SANITY CHECKS", 'check(f"4 Label window is {WINDOW} days on every row (cut at day {CHURN_DAYS})", ok_window,',
        'check((f"4 Label window runs from the checkpoint to day {CHURN_DAYS} on every row" if LABEL_TO_HORIZON else f"4 Label window is {WINDOW} days on every row (cut at day {CHURN_DAYS})"), ok_window,')
    rep(nb, "#  3. SANITY CHECKS", 'bool(rates.between(0.005 * WINDOW / 15, 0.15 * WINDOW / 15).all())',
        'bool(rates.between(*((0.005, 0.40) if LABEL_TO_HORIZON else (0.005 * WINDOW / 15, 0.15 * WINDOW / 15))).all())')
    rep(nb, "#  MODEL HELPERS", '"top 20% precision %", "top 20% recall %"]   # 20%: v20',
        '"top 20% precision %", "top 20% recall %",\n           "top 1% accuracy %", "top 2% accuracy %", "top 20% accuracy %"]   # 20%: v20; accuracy at every cut: v1-90d')

m = load("model"); rename(m)
s = src(m, 1); a_ = s.index("CHANGE = ("); b_ = s.index("\n\n", a_); m["cells"][1]["source"] = (s[:a_] + 'VERSION_NOTE = "churn_90d"\nCHANGE = ("' + CH + '")' + s[b_:]).splitlines(True)
rep(m, "#  1. SETTINGS", 'VERSION = "v20"', 'VERSION = "v1-90d"')
rep(m, "#  1. SETTINGS", 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-09-30"', 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-07-31"')
common(m)
R = "#  4. RESULTS"; i = idx(m, R); s = src(m, i); a_ = s.index("# ---- alert simulation")
EARLY = r'''# ---- EARLY CATCH (v1-90d): how early the model catches each customer who asks to return by day CHURN_DAYS ----
#    flag     : on each checkpoint S, the riskiest share of that day's active customers (out-of-fold scores, report months only)
#    churners : every customer of the report months whose full-return request falls on day 0..CHURN_DAYS (MoEngage id or not)
#    caught   : flagged on a checkpoint before asking (a customer has rows only until they ask); caught by day X = first flag <= X
#    notice   : request day minus the first flag; never catchable = asked before the first checkpoint
CATCH_SHARES = [0.01, 0.02, 0.05, 0.10, 0.20]
nan_ = float("nan")
dr = data.loc[rep, ["user_id", "scoring_day"]].reset_index(drop=True)
dr["p"] = OOF[("current", BEST)][rep]
dr["rank"] = dr.groupby("scoring_day")["p"].rank(ascending=False, method="first")
dr["n_day"] = dr.groupby("scoring_day")["p"].transform("size")
kr = k if not REPORT_MONTHS else k[pd.to_datetime(k["acquired"]).dt.strftime("%Y-%m").isin(REPORT_MONTHS)]
chs = kr.loc[kr["outcome"] == OUTCOMES[0]].set_index("user_id")["decision_day_n"]
dr["req"] = dr["user_id"].map(chs)
n_ch, n_cust = len(chs), kr["user_id"].nunique()
cp_rows, cum_rows, lead_rows, left_rows, cust_rows = [], [], [], [], []
left_grp = pd.cut(chs, [-1, 45, 80, CHURN_DAYS], labels=["left on days 0-45", "left on days 46-80", f"left on days 81-{CHURN_DAYS}"])
for sh in CATCH_SHARES:
    fl = dr[dr["rank"] <= sh * dr["n_day"]]
    for S_ in sorted(dr["scoring_day"].unique()):
        a = dr[dr["scoring_day"] == S_]; f = fl[fl["scoring_day"] == S_]
        fut, cau = int(a["req"].ge(S_).sum()), int(f["req"].ge(S_).sum())
        cp_rows.append({"share %": 100 * sh, "checkpoint day": int(S_), "active customers": len(a), "future churners": fut, "flagged": len(f),
                        "caught": cau, "precision %": round(100 * cau / max(len(f), 1), 2), "future churners caught %": round(100 * cau / max(fut, 1), 2),
                        "median notice (days)": float((f.loc[f["req"].ge(S_), "req"] - S_).median()) if cau else nan_,
                        "churners gone before this day": int((chs < S_).sum())})
    first = fl[fl["req"].ge(fl["scoring_day"])].groupby("user_id")["scoring_day"].min()
    notice = chs.reindex(first.index) - first
    cum_rows.append({"share %": 100 * sh, "churners": n_ch, "caught %": round(100 * len(first) / n_ch, 2),
                     **{f"caught by day {int(S_)} %": round(100 * (first <= S_).sum() / n_ch, 2) for S_ in SCORING_DAYS},
                     f"asked before day {min(SCORING_DAYS)} (never catchable) %": round(100 * (chs < min(SCORING_DAYS)).sum() / n_ch, 2)})
    lead_rows.append({"share %": 100 * sh, "caught 45+ days before asking %": round(100 * (notice >= 45).sum() / n_ch, 2),
                      "caught 30-44 days before %": round(100 * notice.between(30, 44).sum() / n_ch, 2),
                      "caught 15-29 days before %": round(100 * notice.between(15, 29).sum() / n_ch, 2),
                      "caught under 15 days before %": round(100 * (notice < 15).sum() / n_ch, 2),
                      "never caught %": round(100 * (n_ch - len(first)) / n_ch, 2)})
    for g_, ids in chs.groupby(left_grp, observed=False).groups.items():
        left_rows.append({"share %": 100 * sh, "when they left": str(g_), "churners": len(ids), "caught %": round(100 * first.index.isin(ids).sum() / max(len(ids), 1), 2)})
    fc = set(fl["user_id"]); tp = len(first); fp = len(fc) - tp; fn = n_ch - tp; tn = n_cust - tp - fp - fn
    cust_rows.append({"share %": 100 * sh, "customers flagged": len(fc), "churners caught": tp, "precision %": round(100 * tp / max(len(fc), 1), 2),
                      "recall %": round(100 * tp / max(n_ch, 1), 2), "accuracy %": round(100 * (tp + tn) / max(n_cust, 1), 2)})
CATCH_CHECKPOINT, CATCH_CUM, CATCH_LEAD, CATCH_LEFT, CATCH_CUSTOMER = (pd.DataFrame(r_) for r_ in (cp_rows, cum_rows, lead_rows, left_rows, cust_rows))
ALERTS = CATCH_CUM
print(f"\nEARLY CATCH ({BEST}, out-of-fold, joining months {REPORT_MONTHS or 'all'}): {n_ch:,} customers asked to return within {CHURN_DAYS} days, of {n_cust:,}")
print("\nBy checkpoint (flag = riskiest share of that day's active customers):"); print(CATCH_CHECKPOINT.to_string(index=False))
print("\nCaught by each checkpoint, as a share of all churners:"); print(CATCH_CUM.to_string(index=False))
print("\nHow many days before asking they were first caught (share of all churners):"); print(CATCH_LEAD.to_string(index=False))
print("\nCaught by when they left:"); print(CATCH_LEFT.pivot(index="when they left", columns="share %", values="caught %").to_string())
print("\nPer customer (flagged at any checkpoint before asking):"); print(CATCH_CUSTOMER.to_string(index=False))
'''
m["cells"][i]["source"] = (s[:a_] + EARLY).splitlines(True)
M = "#  MLFLOW: log this run"
rep(m, M, '"14_precision_top20": "top 20% precision %", "15_recall_top20": "top 20% recall %"}',
    '"14_precision_top20": "top 20% precision %", "15_recall_top20": "top 20% recall %",\n            "16_accuracy_top1": "top 1% accuracy %", "17_accuracy_top2": "top 2% accuracy %", "18_accuracy_top20": "top 20% accuracy %"}')
rep(m, M, '            mlflow.log_text(ALERTS.to_csv(index=False), "alert_simulation.csv")\n',
    '            for name_, tab_ in {"early_catch_by_checkpoint": CATCH_CHECKPOINT, "early_catch_cumulative": CATCH_CUM, "early_catch_lead_time": CATCH_LEAD,\n'
    '                                "early_catch_by_when_left": CATCH_LEFT, "early_catch_per_customer": CATCH_CUSTOMER}.items():\n'
    '                mlflow.log_text(tab_.to_csv(index=False), f"{name_}.csv")\n'
    '            c10_ = CATCH_CUM.set_index("share %").loc[10.0]; l10_ = CATCH_LEAD.set_index("share %").loc[10.0]; u10_ = CATCH_CUSTOMER.set_index("share %").loc[10.0]\n'
    '            mlflow.log_metrics({"catch10_by_day30_pct": float(c10_["caught by day 30 %"]), "catch10_by_day60_pct": float(c10_["caught by day 60 %"]),\n'
    '                                "catch10_total_pct": float(c10_["caught %"]), "catch10_30plus_days_early_pct": float(l10_["caught 45+ days before asking %"] + l10_["caught 30-44 days before %"]),\n'
    '                                "customer10_precision_pct": float(u10_["precision %"]), "customer10_recall_pct": float(u10_["recall %"])})\n')
json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1)

o = load("oot_test"); rename(o); common(o)
rep(o, "#  1. SETTINGS", 'VERSION = "v20"', 'VERSION = "v1-90d"')
rep(o, "#  1. SETTINGS", 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-10-31"', 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-08-31"')
rep(o, "#  1. SETTINGS", 'TRAIN_MONTHS = ["2026-07", "2026-08"]', 'TRAIN_MONTHS = ["2026-07"]')
rep(o, "#  1. SETTINGS", 'TEST_MONTHS = ["2026-09"]', 'TEST_MONTHS = ["2026-08"]')
i = idx(o, "#  1. SETTINGS"); s = src(o, i); a_ = s.index("TEST_SCORING_DAYS = "); b_ = s.index("\n", a_)
o["cells"][i]["source"] = (s[:a_] + "TEST_SCORING_DAYS = [15, 30, 45, 60, 75]       # checkpoints measured on the test month (final labels only)" + s[b_:]).splitlines(True)
rep(o, "#  1. SETTINGS", 'CHANGE = "Out-of-time test: train July + August joiners, test September joiners on scoring days 3-38"',
    'CHANGE = "Out-of-time test of the 90-day model: train July joiners, test August joiners (final labels) on checkpoints 15-75"')
json.dump(o, open("out90/churn_90d_oot_test.ipynb", "w"), indent=1)


# ---- v1-90d adjustments after the 17-Dec strict test: product mix passes on the 90-day label, order-system events do not ----
def tidy(nb, model_nb):
    S1 = "#  1. SETTINGS"
    rep(nb, S1, 'CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions", "product mix", "order system events"]',
        'CURRENT_BLOCKS = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions", "product mix"]   # order system events: built, not used (failed the 17-Dec test on the 90-day label)')
    rep(nb, S1, '# v20 option: True = the label is "asks to return any time from S up to day CHURN_DAYS" (per customer, riskiest 10%: 7.6% -> 8.2% precision in the 17-Dec test); False = the 7-day window',
        '# True (churn_90d): the label is "asks to return any time from the checkpoint up to day CHURN_DAYS"; False = a WINDOW-day label')
    if model_nb:
        rep(nb, "#  MLFLOW: log this run", 'RUN_NAME = f"{VERSION} | {WINDOW}-day window | data to {DATA_END:%d-%b-%Y}"',
            'RUN_NAME = f"{VERSION} | " + (f"to day {CHURN_DAYS}" if LABEL_TO_HORIZON else f"{WINDOW}-day window") + f" | data to {DATA_END:%d-%b-%Y}"')
        i = next(i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown" and "**Alert simulation**" in "".join(c["source"]))
        t = "".join(nb["cells"][i]["source"]); a = t.index("**Alert simulation**"); b = t.index("Row metrics (PR-AUC")
        nb["cells"][i]["source"] = (t[:a] + "**Early catch** (end of the results, churn_90d): on each checkpoint (days 15, 30, 45, 60, 75) the riskiest 1, 2, 5, 10 or 20% of that day's\n"
            "active customers are flagged. Tables: by checkpoint (future churners caught, precision, median days of notice); caught by each checkpoint as a\n"
            "share of all churners of the joining month; how many days before asking they were first caught; catch rate by when they left; and per customer\n"
            "(precision, recall, accuracy when a customer counts once if flagged at any checkpoint before asking).\n" + t[b:]).splitlines(True)
tidy(m, True); json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1)
tidy(o, False); json.dump(o, open("out90/churn_90d_oot_test.ipynb", "w"), indent=1)

# ---- advisor fixes: per-customer PR-AUC / ROC-AUC, calls, label wording ----
rep(m, "#  4. RESULTS", '    cust_rows.append({"share %": 100 * sh, "customers flagged": len(fc), "churners caught": tp,',
    '    cust_rows.append({"share %": 100 * sh, "calls (flags over all checkpoints)": len(fl), "customers flagged": len(fc), "churners caught": tp,')
rep(m, "#  4. RESULTS", 'CATCH_CHECKPOINT, CATCH_CUM, CATCH_LEAD, CATCH_LEFT, CATCH_CUSTOMER = (pd.DataFrame(r_) for r_ in (cp_rows, cum_rows, lead_rows, left_rows, cust_rows))\n',
    'CATCH_CHECKPOINT, CATCH_CUM, CATCH_LEAD, CATCH_LEFT, CATCH_CUSTOMER = (pd.DataFrame(r_) for r_ in (cp_rows, cum_rows, lead_rows, left_rows, cust_rows))\n'
    '# per customer: highest score over their checkpoints (all before asking) against "asked to return by day CHURN_DAYS"; customers with no checkpoint row are left out\n'
    'cmax = dr.groupby("user_id")["p"].max(); cy = cmax.index.isin(chs.index).astype(int)\n'
    'CUSTOMER_PR_AUC, CUSTOMER_ROC_AUC = average_precision_score(cy, cmax), roc_auc_score(cy, cmax)\n')
rep(m, "#  4. RESULTS", 'print("\\nPer customer (flagged at any checkpoint before asking):"); print(CATCH_CUSTOMER.to_string(index=False))\n',
    'print("\\nPer customer (flagged at any checkpoint before asking):"); print(CATCH_CUSTOMER.to_string(index=False))\n'
    'print(f"per customer, highest score over their checkpoints: PR-AUC {CUSTOMER_PR_AUC:.3f} (churn rate {cy.mean():.3f}), ROC-AUC {CUSTOMER_ROC_AUC:.3f}; "\n'
    '      f"{len(cmax):,} customers with a checkpoint row; {n_cust - len(cmax):,} without one (asked or left before day {min(SCORING_DAYS)}, or not eligible) count as not flagged above; "\n'
    '      f"accuracy of always saying \'no churn\' per customer {100 * (1 - n_ch / n_cust):.1f}%")\n')
rep(m, "#  MLFLOW: log this run", '"customer10_precision_pct": float(u10_["precision %"]), "customer10_recall_pct": float(u10_["recall %"])})',
    '"customer10_precision_pct": float(u10_["precision %"]), "customer10_recall_pct": float(u10_["recall %"]),\n'
    '                                "customer_pr_auc": float(CUSTOMER_PR_AUC), "customer_roc_auc": float(CUSTOMER_ROC_AUC)})')
for nb_, old_w in ((m, '| window {WINDOW} days ({WINDOW_NOTE}) |'), (o, '| window {WINDOW} days |')):
    rep(nb_, "log to MLflow: {LOG_RUN}", old_w,
        '| " + (f"label: asks to return between the checkpoint and day {CHURN_DAYS}" if LABEL_TO_HORIZON else "' + old_w[2:-2].replace("{", "{{").replace("}", "}}").replace("{{WINDOW}}", '" + str(WINDOW) + "').replace("{{WINDOW_NOTE}}", '" + WINDOW_NOTE + "') + '") + f" |')
json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1); json.dump(o, open("out90/churn_90d_oot_test.ipynb", "w"), indent=1)

# ---- cohort funnel by days before asking (user definition 17-Dec: flagged at least 30 / 45 days before the return request) ----
rep(m, "#  4. RESULTS", '    fc = set(fl["user_id"]); tp = len(first);',
    '    funnel_rows.append({"share %": 100 * sh, "joined": n_cust, "churned within 90 days": n_ch, "caught before asking": len(first),\n'
    '                        "caught 30+ days before asking": int((notice >= 30).sum()), "caught 45+ days before asking": int((notice >= 45).sum()),\n'
    '                        "caught % of churners": round(100 * len(first) / n_ch, 2), "30+ days % of churners": round(100 * (notice >= 30).sum() / n_ch, 2),\n'
    '                        "45+ days % of churners": round(100 * (notice >= 45).sum() / n_ch, 2)})\n'
    '    fc = set(fl["user_id"]); tp = len(first);')
rep(m, "#  4. RESULTS", 'cp_rows, cum_rows, lead_rows, left_rows, cust_rows = [], [], [], [], []', 'cp_rows, cum_rows, lead_rows, left_rows, cust_rows, funnel_rows = [], [], [], [], [], []')
rep(m, "#  4. RESULTS", 'CATCH_CHECKPOINT, CATCH_CUM, CATCH_LEAD, CATCH_LEFT, CATCH_CUSTOMER = (pd.DataFrame(r_) for r_ in (cp_rows, cum_rows, lead_rows, left_rows, cust_rows))\n',
    'CATCH_CHECKPOINT, CATCH_CUM, CATCH_LEAD, CATCH_LEFT, CATCH_CUSTOMER, CATCH_FUNNEL = (pd.DataFrame(r_) for r_ in (cp_rows, cum_rows, lead_rows, left_rows, cust_rows, funnel_rows))\n')
rep(m, "#  4. RESULTS", 'print(f"\\nEARLY CATCH ({BEST}, out-of-fold, joining months {REPORT_MONTHS or \'all\'}): {n_ch:,} customers asked to return within {CHURN_DAYS} days, of {n_cust:,}")\n',
    'print(f"\\nEARLY CATCH ({BEST}, out-of-fold, joining months {REPORT_MONTHS or \'all\'}): {n_ch:,} customers asked to return within {CHURN_DAYS} days, of {n_cust:,}")\n'
    'print("\\nCOHORT FUNNEL: joined -> churned within 90 days -> caught before asking -> caught 30+ days before asking -> caught 45+ days before asking")\n'
    'print("(days before asking = request day minus the first checkpoint the customer was flagged on: the time the team has to act; e.g. asked on day 85, flagged on day 45 = 40 days)")\n'
    'print(CATCH_FUNNEL.to_string(index=False))\n')
rep(m, "#  MLFLOW: log this run", '"early_catch_by_when_left": CATCH_LEFT, "early_catch_per_customer": CATCH_CUSTOMER}.items():',
    '"early_catch_by_when_left": CATCH_LEFT, "early_catch_per_customer": CATCH_CUSTOMER, "cohort_funnel": CATCH_FUNNEL}.items():')
rep(m, "#  MLFLOW: log this run", '"customer_pr_auc": float(CUSTOMER_PR_AUC), "customer_roc_auc": float(CUSTOMER_ROC_AUC)})',
    '"customer_pr_auc": float(CUSTOMER_PR_AUC), "customer_roc_auc": float(CUSTOMER_ROC_AUC),\n'
    '                                "catch10_45plus_days_early_pct": float(CATCH_FUNNEL.set_index("share %").loc[10.0, "45+ days % of churners"])})')
json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1)

# ---- per-customer lead time (17/18-Dec): for each churner, when the model first flagged them and how many days before asking ----
LEAD_CODE = """
# ---- PER-CUSTOMER LEAD TIME: for every churner, the first checkpoint the model flagged them on (riskiest LEAD_SHARE of that day's
#      active customers) and how many days before their return request that was. Example: asked on day 85, first flagged on day 15
#      = 70 days before asking -> bucket "60+ days". Also the first flag day at every other call share and their riskiest rank.
LEAD_SHARE = 0.10
pre_ = dr[dr["req"].ge(dr["scoring_day"])].assign(pct=lambda x: 100 * x["rank"] / x["n_day"])     # churner rows on or before the request day
def lead_bucket(first_day, req_day, scored):
    gap = req_day - first_day
    return pd.Series(np.select([first_day.notna() & (gap >= 60), first_day.notna() & (gap >= 45), first_day.notna() & (gap >= 30),
                                first_day.notna() & (gap >= 15), first_day.notna(), req_day < min(SCORING_DAYS), ~scored],
                               ["caught 60+ days before", "caught 45-59 days before", "caught 30-44 days before", "caught 15-29 days before",
                                "caught under 15 days before", f"asked before day {min(SCORING_DAYS)} (first checkpoint)", "not scored (not eligible)"],
                               "not caught"), index=first_day.index)
LEAD_ORDER = ["caught 60+ days before", "caught 45-59 days before", "caught 30-44 days before", "caught 15-29 days before", "caught under 15 days before",
              "not caught", f"asked before day {min(SCORING_DAYS)} (first checkpoint)", "not scored (not eligible)"]
CHURNER_LEAD = pd.DataFrame(index=pd.Index(chs.index, name="user_id"))
CHURNER_LEAD["joined"] = pd.to_datetime(kr.set_index("user_id")["acquired"]).reindex(CHURNER_LEAD.index).dt.date
CHURNER_LEAD["request_day"] = chs.astype(int)
scored_ = CHURNER_LEAD.index.isin(pre_["user_id"])
lead_counts_ = {}
for sh in CATCH_SHARES:
    f_ = pre_[pre_["rank"] <= sh * pre_["n_day"]].groupby("user_id")["scoring_day"].min().reindex(CHURNER_LEAD.index)
    CHURNER_LEAD[f"first_flag_day_top{int(100 * sh)}"] = f_
    lead_counts_[f"riskiest {int(100 * sh)}%"] = lead_bucket(f_, CHURNER_LEAD["request_day"], scored_).value_counts()
main_ = CHURNER_LEAD[f"first_flag_day_top{int(100 * LEAD_SHARE)}"]
CHURNER_LEAD["days_before_asking"] = CHURNER_LEAD["request_day"] - main_
CHURNER_LEAD["lead_bucket"] = lead_bucket(main_, CHURNER_LEAD["request_day"], scored_)
best_ = pre_.sort_values(["pct", "scoring_day"]).drop_duplicates("user_id").set_index("user_id")
CHURNER_LEAD["best_rank_pct"] = best_["pct"].reindex(CHURNER_LEAD.index).round(2)
CHURNER_LEAD["best_rank_day"] = best_["scoring_day"].reindex(CHURNER_LEAD.index)
CHURNER_LEAD = CHURNER_LEAD.reset_index().sort_values(["days_before_asking", "best_rank_pct"], ascending=[False, True], na_position="last")
LEAD_TABLE = pd.DataFrame(lead_counts_).reindex(LEAD_ORDER).fillna(0).astype(int)
LEAD_TABLE.loc["all churners"] = LEAD_TABLE.sum()
print(f"\\nPER-CUSTOMER LEAD TIME: {len(CHURNER_LEAD):,} churners; days before asking = request day minus the first checkpoint flagged on")
print(f"churners in each bucket, by call share (the CHURNER_LEAD table uses the riskiest {int(100 * LEAD_SHARE)}%):")
print(LEAD_TABLE.to_string())
show_ = CHURNER_LEAD.drop(columns="user_id") if not globals().get("SHOW_IDS", True) else CHURNER_LEAD
if "display" in globals():
    display(show_)
else:
    print(show_.head(10).to_string(index=False))
"""
i = idx(m, "#  4. RESULTS"); s_ = src(m, i); m["cells"][i]["source"] = (s_.rstrip("\n") + "\n" + LEAD_CODE).splitlines(True)
rep(m, "#  MLFLOW: log this run", '"early_catch_by_when_left": CATCH_LEFT, "early_catch_per_customer": CATCH_CUSTOMER, "cohort_funnel": CATCH_FUNNEL}.items():',
    '"early_catch_by_when_left": CATCH_LEFT, "early_catch_per_customer": CATCH_CUSTOMER, "cohort_funnel": CATCH_FUNNEL,\n'
    '                                "churner_lead_time": CHURNER_LEAD, "lead_buckets": LEAD_TABLE.reset_index(names="bucket")}.items():')
json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1)

# ---- 18-Dec: optional block "cart and checkout" (built always; in CURRENT_BLOCKS only if it passes the strict test) ----
CART = """# =============================================================================
#  OPTIONAL BLOCK: CART AND CHECKOUT   added 18-Dec-2026 (churn_90d)
#  TO USE IT IN THE MODEL: keep "cart and checkout" in CURRENT_BLOCKS in the Settings cell (it is always built).
#
#    source  : MoEngage events of the cohort (same table, IST-day and export-day rules as the app-behaviour cell)
#    families and features (each: events on days 0..S-1 exported before S, and days from the last one to S, 999 = never):
#      cart_view        Cart Viewed, Go To Cart, Product Added to Cart
#      checkout         Order Summary Loaded (the checkout summary of a new order)
#      order_placed     Order Placed
#    plus checkout_no_order_days: days before S with a checkout visit and no order placed that day (abandoned checkout)
#    why     : customers who keep shopping and add orders after joining are building their home with us; customers who reach
#              checkout and stop, or never come back to the cart, may be losing interest
# =============================================================================
CART_BLOCK = "cart and checkout"
CART_FAMILIES = {"cart_view": ["Cart Viewed", "Go To Cart", "Product Added to Cart"], "checkout": ["Order Summary Loaded"], "order_placed": ["Order Placed"]}
CART_FEATURES = [f"{fam}_{col}" for fam in CART_FAMILIES for col in ["events", "days_since_last"]] + ["checkout_no_order_days"]
CART_FAMILY_OF = {e_: fam for fam, evs in CART_FAMILIES.items() for e_ in evs}

# ---- Spark reads (replaced in local tests) ----
cart_daily = (spark.table(MOE_EVENTS)
              .select("moengage_user_id", "event", "event_timestamp", "export_day")
              .filter(F.col("event").isin(list(CART_FAMILY_OF))
                      & (F.col("export_day") >= d(pd.Timestamp(ACQ_FROM) - pd.Timedelta(days=1)))
                      & (F.col("export_day") <= d(DATA_END + pd.Timedelta(days=3))))
              .join(moe_users, "moengage_user_id")
              .withColumn("day", F.to_date(F.from_utc_timestamp("event_timestamp", "Asia/Kolkata")))
              .groupBy("user_id", "event", "day", "export_day").agg(F.count("*").alias("events"))
              .toPandas())

# ---- pandas from here: days 0-90 after joining, customers with a MoEngage id ----
cd_ = cart_daily.assign(day=pd.to_datetime(cart_daily["day"])).merge(k[["user_id", "acquired"]], on="user_id")
cd_["day_n"] = (cd_["day"] - cd_["acquired"]).dt.days
cd_["avail_n"] = (pd.to_datetime(cd_["export_day"]) - cd_["acquired"]).dt.days
cd_ = cd_[cd_["day_n"].between(0, CHURN_DAYS) & (cd_["day"] <= DATA_END) & cd_["user_id"].isin(seen["user_id"])]
CART_DAILY = cd_.assign(family=cd_["event"].map(CART_FAMILY_OF)).groupby(["user_id", "family", "day_n", "avail_n"], as_index=False)["events"].sum()
# abandoned checkout days: a checkout visit and no order that day (visible once both families' events of that day are exported)
dd_ = CART_DAILY.pivot_table(index=["user_id", "day_n"], columns="family", values=["events", "avail_n"], aggfunc={"events": "sum", "avail_n": "max"}).fillna(0)
ABANDON = dd_[(dd_[("events", "checkout")] > 0) & (dd_[("events", "order_placed")].reindex(dd_.index, fill_value=0) == 0)] if ("events", "order_placed") in dd_.columns else dd_[dd_[("events", "checkout")] > 0]
ABANDON = pd.DataFrame({"avail_n": ABANDON["avail_n"].max(axis=1).to_numpy()}, index=ABANDON.index).reset_index()
print(f"cart and checkout: {len(CART_DAILY):,} customer-family-days; customers per family: "
      + ", ".join(f"{f_} {n:,}" for f_, n in CART_DAILY.groupby("family")["user_id"].nunique().items()) + f"; abandoned-checkout days {len(ABANDON):,}")

def build_cart_checkout(keys):
    \"\"\"Per (user_id, S): events of each family on days 0..S-1 (exported before S), days from the last one to S (999 = never),
    and the number of abandoned-checkout days before S.\"\"\"
    x = CART_DAILY.merge(keys, on="user_id")
    x = x[(x["day_n"] < x["S"]) & (x["avail_n"] < x["S"])]
    g = x.groupby(["user_id", "S", "family"])
    out = pd.concat({"events": g["events"].sum(), "days_since_last": (x["S"] - x["day_n"]).groupby([x["user_id"], x["S"], x["family"]]).min()}, axis=1).unstack("family")
    out.columns = [f"{fam}_{col}" for col, fam in out.columns]
    a = ABANDON.merge(keys, on="user_id"); a = a[(a["day_n"] < a["S"]) & (a["avail_n"] < a["S"])]
    out = out.join(a.groupby(["user_id", "S"]).size().rename("checkout_no_order_days"), how="outer")
    out = out.reindex(index=pd.MultiIndex.from_frame(keys[["user_id", "S"]]), columns=CART_FEATURES)
    for c_ in CART_FEATURES:
        out[c_] = out[c_].fillna(NEVER if c_.endswith("days_since_last") else 0)
    return out.astype(int)

OPTIONAL_BLOCKS[CART_BLOCK] = {"features": CART_FEATURES, "build": build_cart_checkout}
print(f"block '{CART_BLOCK}' registered: {CART_FEATURES}")
"""
for nb_ in (m, o):
    a_ = idx(nb_, "#  OPTIONAL BLOCK: ORDER-SYSTEM EVENTS")
    nb_["cells"][a_ + 1:a_ + 1] = [code_cell(CART)]
    rep(nb_, "#  1. SETTINGS", 'ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions", "product mix", "order system events"]',
        'ALL_BLOCK_NAMES = ["service requests", "days since joining", "checkout facts", "upsell orders", "app behaviour", "account actions", "product mix", "order system events", "cart and checkout"]')
json.dump(m, open("out90/churn_90d_model.ipynb", "w"), indent=1); json.dump(o, open("out90/churn_90d_oot_test.ipynb", "w"), indent=1)

# ---- 18-Dec: out-of-time notebook = train July, test August + September joiners (final 90-day outcomes only) ----
rep(o, "#  1. SETTINGS", 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-08-31"', 'ACQ_FROM, ACQ_TO = "2026-07-01", "2026-09-30"')
rep(o, "#  1. SETTINGS", 'TEST_MONTHS = ["2026-08"]', 'TEST_MONTHS = ["2026-08", "2026-09"]   # rows count only once their 90-day outcome is final (Sep: joined by about 12 Sep with data to 17 Dec)')
rep(o, "#  1. SETTINGS", 'CHANGE = "Out-of-time test of the 90-day model: train July joiners, test August joiners (final labels) on checkpoints 15-75"',
    'CHANGE = "Out-of-time test of the 90-day model: train July joiners, test August and September joiners (final labels) on checkpoints 15-75"')
json.dump(o, open("out90/churn_90d_oot_test.ipynb", "w"), indent=1)

c = load("checks"); rename(c); rep(c, "fig.suptitle(", 'churn request in the next window"', 'churn request ' + 'by day {CHURN_DAYS}"' if False else 'churn request in the label window"'); json.dump(c, open("out90/churn_90d_checks.ipynb", "w"), indent=1)
h = load("history"); rename(h, code_only=True)
t = src(h, 2); k_ = t.index("| v20 | 17-Dec |"); e_ = t.index("\n", k_)
row = ("\n| v1-90d | 17-Dec | **New model, folder churn_90d: 90-day churn** (`CHURN_DAYS` 90): a churner asks to return everything within 90 days of joining. "
       "Checkpoints 15, 30, 45, 60, 75; label = asks to return between the checkpoint and day 90 (`LABEL_TO_HORIZON`). July only. EARLY CATCH tables: churners caught by each "
       "checkpoint and days of notice; accuracy at every cut | gradient boosting | see the MLflow run in churn_90d_experiment | – | – | – | – |")
h["cells"][2]["source"] = (t[:e_] + row + t[e_:]).splitlines(True)
json.dump(h, open("out90/churn_90d_history.ipynb", "w"), indent=1)
print("built out90")
