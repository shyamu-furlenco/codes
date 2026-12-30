# Databricks notebook source
# MAGIC %md
# MAGIC # Churn modeling: tracker of what worked and what did not
# MAGIC
# MAGIC One place for every churn test run so far: what was asked, what was found (with numbers), and whether it worked.
# MAGIC Every number comes from the notebook named in the row, on the date shown. Re-running a notebook can move them.
# MAGIC
# MAGIC **Last updated:** 03-Dec-2026 (data to 02-Dec-2026)
# MAGIC
# MAGIC ### Latest summary (03-Dec-2026)
# MAGIC * **Live model = v14** (`churn_15d_model`, MLflow run "v14 | data to 01-Dec-2026"): PR-AUC **0.209** (v13 0.201), riskiest 1% precision
# MAGIC   **41.9%**, riskiest 2% **33.1%** (recall 24.2%), riskiest 10% 13.9% (recall 51.0%); no-harm check passed (row 54).
# MAGIC * **Precision comes mainly from how the call list is cut:** one cutoff over all scoring days, riskiest 2% (about 550 calls a week)
# MAGIC   or 1% (about 280), instead of the riskiest 10% of each day (11.5%). Still to decide: 1% or 2% (row 52).
# MAGIC * **New features in v14 (account actions):** renewal commitment, bundle break, buy-out pricing, autopay switched off: about +1 point
# MAGIC   of precision at the top of the list, by removing false alarms (row 53).
# MAGIC * **Holds on later joiners:** like-for-like out-of-time test, trained on July + August, tested on September joiners (days 14-35):
# MAGIC   PR-AUC 0.103 vs 0.088 in-time, riskiest 2% precision 15.5% vs 14.5% (`churn_15d_oot_test`, row 55).
# MAGIC * **Who leaves within 45 days:** 44% are moving, 16% need over, 13% cost; delivery / service problems are not the driver for
# MAGIC   days 14-45 (they are for days 0-13). A separate 45-day model is not needed (row 51).
# MAGIC
# MAGIC ### Verdicts
# MAGIC | Verdict | Meaning |
# MAGIC |---|---|
# MAGIC | **WORKED** | a clear signal or a usable result, on a fair comparison |
# MAGIC | **PARTLY** | a signal exists, but it is weak, circular in part, or has a caveat that must be quoted with it |
# MAGIC | **NO SIGNAL** | tested properly, made little or no difference |
# MAGIC | **DROPPED** | built, then left out by decision (reason given) |
# MAGIC | **SUPERSEDED** | replaced by a later, better version (row says which) |
# MAGIC | **NOT RUN** | built but has no saved results yet |
# MAGIC
# MAGIC ### Sections
# MAGIC 1. Scoreboard: what worked / what did not
# MAGIC 2. Models compared
# MAGIC 3. Experiment log (by date)
# MAGIC 4. Method lessons (mistakes found and fixed)
# MAGIC 5. Notebook index (every notebook in this folder)
# MAGIC 6. Open items and next ideas
# MAGIC
# MAGIC ### How to add a test
# MAGIC Add one row to section 3 (date, notebook, question, result with numbers, verdict). If it changes the picture, add it to
# MAGIC section 1 too, and update **Last updated** above.
# MAGIC
# MAGIC **Related docs:** Churn Drivers: Findings So Far (https://claude.ai/artifact/XFuLqymuHiYMHQCc2pXxkH) ·
# MAGIC Early Churn Drivers v2: Findings (https://claude.ai/artifact/RXaNLgKxwKQsJ3zuTV6kr2) ·
# MAGIC Churn Model: Feature Catalogue and Data Prep (https://claude.ai/artifact/5XTVFqg8XtXSqSjZawjD2n)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Scoreboard
# MAGIC
# MAGIC ### What worked (signals worth keeping)
# MAGIC | # | Finding | Evidence | Notebook (date) |
# MAGIC |---|---|---|---|
# MAGIC | W1 | **Plan length** is the biggest split: 1-month plans churn far more | 19.1% early return vs 4-6% for longer plans (orders, 90 days) | Churn Analysis (21-Oct) |
# MAGIC | W2 | **Timing of the plan** drives who leaves next month | plan ends within 30 days: 12.9% return in 30 days vs 1.0% when 180+ days away; paid-until and item age also top the ranking | churn_model_table, history run (11/12-Nov) |
# MAGIC | W3 | **Visiting the in-app return pages before deciding** is the strongest early warning | August joiners: churn by day 90 is 21-28% if their first return visit was in month 1-2, vs 5.1% with no visit | Demo test (13-Nov) |
# MAGIC | W4 | The warning comes **days to weeks ahead** | of churners: 41% last visited the return pages 1-7 days before the churning request, 21% 8-30 days before; 32% gave no earlier visit | Demo test (13-Nov) |
# MAGIC | W5 | **App behaviour alone** predicts early churn about 2.4x better than random | day-30 model: PR-AUC 0.229 vs 0.097; top 10% riskiest = 26% churners, catches 27% of all churners | churn_model_moengage (12-Nov) |
# MAGIC | W6 | **App features add the most** to the full churn model | adding the app block lifts PR-AUC by +0.082 (any return); chatbot and product-concern blocks add almost nothing | churn_model_table, recent run (12-Nov) |
# MAGIC | W7 | **Product category** matters on 1-month plans | mattress +12.3 pp; recliner +15.4, bed +9.2; cribs / kids mattresses ~60% churn | early_churn_drivers_v2 (22-Oct) |
# MAGIC | W8 | **Channel**: mobile web and web customers churn more | +4.3 / +2.4 pp vs Android (1-month plans) | early_churn_drivers_v2 (22-Oct) |
# MAGIC | W9 | **Basket size** on 3+ month plans | 6+ items +6.5 pp (mostly partial returns) | early_churn_drivers_v2 (22-Oct) |
# MAGIC | W10 | **Return reasons**: about 39% of known reasons are controllable | price 14.8%, within-city move 12.1%, swap 7.5%, quality 3.2% of known reasons | return_reason_classifier_v2 (22-Oct) |
# MAGIC | W11 | **Why people leave at lock-in end** differs from before it | at lock-in end: need over 28.1%, price 15.3%, swap 11.2%; before lock-in: need over 22.5%, quality 4.4% | return_reasons_x_drivers (2-Nov) |
# MAGIC | W12 | **How deep into the return flow** someone went adds to count and recency | 15-day churn: opened only 5.4%, selected items 14.9%, declined the offers 15.3% (last visit 1-7 days: 8.9% vs 19.9-21.8%). Model PR-AUC 0.084 -> 0.104, better on 4 / 4 folds; top 5% precision 13.5% -> 15.2%; top 10% flat | churn_feature_table_aug v5 (19-Nov) |
# MAGIC | W14 | **Service requests separate fixers from leavers** | among return-flow visitors, a submitted concern halves 15-day churn (1-7 days: 9.9% vs 15.7%; declined offers: 7.7% vs 17.2% with an open concern); 4-fold PR-AUC +0.006 (gradient boosting) / +0.008 (logistic regression) on 4 / 4 folds | churn_feature_table_aug v6 (19-Nov, local test) |
# MAGIC | W15 | **Checkout facts and upsell orders** predict who leaves within the same scoring day | 15-day churn: 1 item 3.4% vs 5+ items 1.9%; mobile web 3.6% vs iOS 2.4%; ordered more after joining 1.2% vs 2.9%. Within-day PR-AUC +0.020 (checkout) and +0.007 (upsell) | churn_feature_table_aug v7 (19-Nov, local test) |
# MAGIC | W16 | **Autopay / renewal, tenure-extension and shopping app events** | no return-page use: autopay-pitch users 2.4% vs 1.5% churn; return-page users: shoppers 5.7% vs 11.1%, tenure extenders 5.6% vs 10.3%. 4-fold within-day PR-AUC +0.014 on top of everything else | churn_feature_table_aug v8 (20-Nov) |
# MAGIC | W13 | **Days since joining** is a strong signal on its own for the next-15-day label | removing it cut PR-AUC 0.148 -> 0.084 (v1 -> v2); it measures closeness to the lock-in end (day ~91 for 99.6% of joiners). Added back in v7 as an optional block (pooled +0.037, within-day +0.004) | churn_feature_table_aug (17 / 19-Nov) |
# MAGIC | W17 | **How the call list is cut** sets precision more than any feature | same v13 scores: riskiest 10% of each day 11.5% precision -> one cutoff over all days, riskiest 2% **31.7%** (recall 23.4%), riskiest 1% **40.1%** (14.8%); out-of-time 24.0% / 31.6%. One cutoff beats per-day cutting at the same number of calls (precision and recall) | local, v13 scores (03-Dec) |
# MAGIC | W18 | **Account actions** (renewal commitment, bundle break, buy-out pricing, autopay switched off) | they remove false alarms: return-page visitors who are renewing, buying out or splitting a bundle leave far less (16% in 15 days). v14 live: PR-AUC 0.201 -> 0.209, riskiest 2% precision 33.1%, riskiest 1% 41.9%, no-harm pass | churn_15d_model v14 (02-Dec run, data to 01-Dec) |
# MAGIC | W19 | **The model holds on later joiners** | like for like (same 4 fold models, features, rules, day mix), September joiners days 14-35: PR-AUC 0.103 vs 0.088 in-time, riskiest 2% precision 15.5% vs 14.5% | churn_15d_oot_test (03-Dec run, data to 02-Dec) |
# MAGIC
# MAGIC ### What did not work (or must be quoted with a caveat)
# MAGIC | # | Finding | Evidence | Notebook (date) |
# MAGIC |---|---|---|---|
# MAGIC | N1 | **Late delivery does not raise churn** | 3-7 days late: -1.0 pp | Churn Analysis (21-Oct) |
# MAGIC | N2 | **Old appliance models as a group do not churn more** (manager's hypothesis) | odds ratio 0.95 (0.73 on 3+ month plans); only a few low-spec models do (front-load 6 kg 32% vs 10%) | early_churn_drivers_v2 (22-Oct) |
# MAGIC | N3 | **Tickets raised** show no churn signal | non-cancelled tickets 1.5% of churners vs 2.0% of stayers | Ticket Raised and Chat bot data (reviewed 29-Oct) |
# MAGIC | N4 | **Chatbot features** add almost nothing in the model | used by 22.9% of churners vs 9.6% of stayers, but the chatbot block adds only +0.0045 PR-AUC | Tickets notebook (29-Oct); churn_model_table recent (12-Nov) |
# MAGIC | N5 | **Product concerns** add almost nothing | concerns block adds +0.002 PR-AUC | churn_model_table recent (12-Nov) |
# MAGIC | N6 | **Lock-in timing as a model feature** | built, then DROPPED by decision: not useful as a model input | churn_by_lockin_timing (2-Nov) |
# MAGIC | N7 | **"Churners all visit the return pages"** is circular, not a finding | 97% of August churners visited them, but they have to, to place the return. Once the request day is cut off, the real gap is 35% vs 15% in month 1 | Demo test (13-Nov) |
# MAGIC | N8 | **Dues / payment pages** look strong but are partly circular | top "reasons" signal in the day-30 model, but 54% of settlement-page days also have a return-screen visit the same day | churn_model_moengage (12-Nov) |
# MAGIC | N9 | **Most return-page visitors stay** | of customers whose first visit was in month 1, 79% had not fully churned by day 90 | Demo test (13-Nov) |
# MAGIC | N10 | **A third of churners give no app warning** before the day they ask to leave | of 2,178 August-joiner churners, 709 (32.6%) had no return event before the request day: 638 only in the request session, 71 none at all. Early (day 0-14) requests: 48.5% | churn_feature_table_aug (19-Nov) |
# MAGIC | N11 | **Dues pages add nothing** to the 15-day model | with vs without dues: PR-AUC 0.104 vs 0.101 (4-fold 0.106 vs 0.105); 85% of dues days also have a return-flow event | churn_feature_table_aug v4 / v5 (18-19-Nov) |
# MAGIC | N12 | **Churner-vs-stayer behaviours one by one** (FAQ / dispute pages, renewal offers, refunds list, autopay accepted, plan merge, care add-on pages) | each alone: no gain at the top of the list (strict 12-fold test on riskiest-2% precision); measured before the scoring day they are rare and overlap with the return flow | local strict test (03-Dec) |
# MAGIC | N13 | **Bad delivery / service experience does not explain day 14-45 churn** | customers with a delivery or service problem leave by day 45 at 2.7% vs 2.6% without; water-purifier customers leave less (1.6% vs 2.8%). Only days 0-13 leavers are a "bad start" (product / service problem 40% vs 16%) | local 45-day profile (03-Dec) |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Models compared
# MAGIC
# MAGIC PR-AUC = how well the model ranks churners first (random guessing scores the base rate). Top 10% catch = share of all
# MAGIC churners found among the 10% riskiest customers.
# MAGIC
# MAGIC | Model | Population / label | Test | Base rate | PR-AUC | x random | Top 10% catch | Notebook (date) |
# MAGIC |---|---|---|---|---|---|---|---|
# MAGIC | History run, any return | customer-months Jul-2024 to Oct-2026, return in next 30 days | last 6 months (time split) | 9.7% | 0.205 | 2.1x | 24.4% | churn_model_table (11/12-Nov) |
# MAGIC | History run, full exit | same, leaves completely in next 30 days | last 6 months | 6.8% | 0.174 | 2.6x | 30.6% | churn_model_table (11/12-Nov) |
# MAGIC | Recent run, any return | weekly snapshots Aug-Sep 2026, all features incl. app + chatbot | 1 in 4 customers held out | 9.1% | 0.278 | 3.1x | 33.2% | churn_model_table (12-Nov) |
# MAGIC | Recent run, full exit | same | 1 in 4 customers | 6.4% | 0.236 | 3.7x | 36.2% | churn_model_table (12-Nov) |
# MAGIC | Day-30 early churn, app only | joiners 27-Jun to 6-Aug, full churn on days 30-90 | 1 in 4 customers | 9.7% | 0.229 | 2.4x | 27.0% | churn_model_moengage (12-Nov) |
# MAGIC | Day-30, app only, without return pages | same, return / retention / buy-out pages removed | 1 in 4 customers | 9.7% | 0.188 | 1.9x | 23.4% | churn_model_moengage (12-Nov) |
# MAGIC
# MAGIC **Notes**
# MAGIC * The recent run scores higher partly because it includes app data, and its customer split is not a forecast of a
# MAGIC   future month.
# MAGIC * In every model the in-app return flow is the top feature; the "without return pages" rows show what is left without it.
# MAGIC * Day-30 model, contacting the top 10% riskiest on day 30: 583 customers, 152 churners (precision 26%, recall 27%).
# MAGIC
# MAGIC **churn_feature_table_aug (added 19-Nov):** August-2026 joiners, one row per customer per scoring day (15, 30, 45, 60, 75),
# MAGIC label = churning request in the next 15 days, 1 in 4 customers held out. Full history: the change log and run log in that notebook.
# MAGIC
# MAGIC | Model | Population / label | Test | Base rate | PR-AUC | x random | Top 5% precision | Top 10% precision | Notebook (date) |
# MAGIC |---|---|---|---|---|---|---|---|---|
# MAGIC | v1: return flow + dues + days since joining + renewal | as above | 1 in 4 customers | ~2.5% | 0.148 | ~5.9x | – | – | churn_feature_table_aug (17-Nov) |
# MAGIC | v2: app only, 12 columns (days since joining removed) | as above | 1 in 4 customers | 2.5% | 0.084 | 3.4x | – | 10.1% | churn_feature_table_aug (17-Nov) |
# MAGIC | v4: app only, 4 columns (logistic regression) | as above | 1 in 4 customers | 2.6% | 0.084 | 3.3x | 13.3% | 10.6% | churn_feature_table_aug (18-Nov) |
# MAGIC | v5: + return depth (gradient boosting) | as above | 1 in 4 customers (4-fold mean 0.106) | 2.6% | **0.104** | 4.0x | 15.2% | 10.6% | churn_feature_table_aug (19-Nov) |
# MAGIC | v7: + days since joining, checkout facts, upsell orders (gradient boosting) | as above | 1 in 4 customers (4-fold mean 0.188; within-day 0.138) | 2.6% | **0.199** | 7.7x | 19.0% | 12.9% | churn_feature_table_aug (19-Nov, local test) |
# MAGIC | v8: + app behaviour (gradient boosting) | as above | 1 in 4 customers (4-fold mean 0.201; within-day 0.151) | 2.6% | **0.202** | 7.8x | 20.7% | 13.5% | churn_feature_table_aug (20-Nov, local test) |
# MAGIC
# MAGIC **Metric tracker: every version on the same data and code (4-fold mean, gradient boosting, recomputed 20-Nov, data to 18-Nov)**
# MAGIC
# MAGIC | Version | PR-AUC | Within-day PR-AUC | ROC-AUC | Top 5% precision / recall / accuracy | Top 10% precision / recall / accuracy |
# MAGIC |---|---|---|---|---|---|
# MAGIC | v4 return flow + dues | 0.090 | 0.096 | 0.680 | 14.3% / 25.9% / 93.66% | 11.3% / 40.8% / 89.50% |
# MAGIC | v5 + return depth | 0.106 | 0.105 | 0.682 | 15.8% / 28.6% / 93.82% | 11.3% / 40.8% / 89.49% |
# MAGIC | v6 + service requests | 0.113 | 0.108 | 0.693 | 16.2% / 29.2% / 93.85% | 11.6% / 41.8% / 89.55% |
# MAGIC | v7.1 + join days, checkout facts, upsells | 0.187 | 0.137 | 0.781 | 20.1% / 36.4% / 94.24% | 13.4% / 48.3% / 89.91% |
# MAGIC | v8 + app behaviour | 0.201 | 0.151 | 0.791 | 21.0% / 38.0% / 94.33% | 13.8% / 49.8% / 89.98% |
# MAGIC
# MAGIC Accuracy of always saying "no churn": 97.23%. At a fixed list size precision, recall and accuracy move together.
# MAGIC | v9 like for like (fixes, no wait) | as above, same rows as v8 | 4-fold | 2.7% | 0.194 | – | 20.3% | 13.3% | churn_feature_table_aug (20-Nov, local test) |
# MAGIC | v9 official (30-day label wait) | days 15-60 only until ~28-Dec | 4-fold | 1.6% | 0.083 (LR 0.091) | – | 8.9% | 5.8% | churn_feature_table_aug (20-Nov, local test) |
# MAGIC | v9 official, user's run 23-Nov (data to 22-Nov) | days 15-60 only | 4-fold | 1.7% | 0.098 LR / 0.094 GB | 5.8x | 10.9% | 6.8% | churn_feature_table_aug (23-Nov) |
# MAGIC **15-day model, precision focus (best model = gradient boosting; riskiest x% = one cutoff over all rows compared)**
# MAGIC
# MAGIC | Model / test | Rows compared | PR-AUC | ROC-AUC | Riskiest 1% precision | Riskiest 2% precision / recall | Riskiest 10% precision / recall | Notebook (date) |
# MAGIC |---|---|---|---|---|---|---|---|
# MAGIC | v13, 4-fold | Jul + Aug joiners, days 14-84 | 0.201 | 0.801 | – | – | 13.6% / 50.3% | churn_15d_model (user's run, data to 30-Nov) |
# MAGIC | v14, 4-fold | Jul + Aug joiners, days 14-84 | **0.209** | 0.802 | **41.9%** | **33.1% / 24.2%** | 13.9% / 51.0% | churn_15d_model (user's run, data to 01-Dec) |
# MAGIC | v14 in-time, same days as the test | Jul + Aug joiners, days 14-35, test's day mix | 0.088 | 0.713 | 19.3% | 14.5% / 22.7% | – | churn_15d_oot_test (user's run, data to 02-Dec) |
# MAGIC | v14 out-of-time | **September joiners**, days 14-35 | **0.103** | 0.740 | 20.9% | 15.5% / 24.1% | 5.8% / 45.5% | churn_15d_oot_test (user's run, data to 02-Dec) |
# MAGIC
# MAGIC Days 14-35 have 1.1-1.5% churn (2.7% over all days), so the out-of-time rows are compared with the in-time row on the same days, not with v14's headline.
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Experiment log (by date)
# MAGIC
# MAGIC | # | Date | Notebook | Question | Result | Verdict |
# MAGIC |---|---|---|---|---|---|
# MAGIC | 1 | 21-Oct | Churn Analysis | What drives early returns (90 days) at order level: source, tenure, CIBIL, offer, delivery, category, items? | 326,693 orders, 15.8% churn. 1-month plans 19.1%; mattress +9.5 pp; MWEB +3.4 pp; offer -2.5 pp; CIBIL 800+ +3.2 pp; late delivery no effect. Exit given a return: 69% | SUPERSEDED by #2 (pooled plans hid effects) |
# MAGIC | 2 | 22-Oct | early_churn_drivers_v2 | Same, split 1-month vs 3+ month plans, like-for-like comparisons | Category and channel matter on 1-month plans; basket size on 3+ month; cancelled / rejected tickets carry the ticket signal; spillover: crib set +17.6 pp, fridge / washer anchor the order (-4.4 / -4.9) | WORKED |
# MAGIC | 3 | 22-Oct | early_churn_drivers_v2 (section 8) | Do old appliance models churn more? | No as a group (OR 0.95); a few low-spec models do | NO SIGNAL (group) |
# MAGIC | 4 | 22-Oct | return_reason_classifier_v2 | Why do customers return? Classify return reasons into groups | Menu covers 83.8%; recent mix: moving city 23.8%, need over 21.0%, price 12.8%; ~39% of known reasons controllable | WORKED (layer 3 embeddings not yet verified) |
# MAGIC | 5 | 29-Oct | Ticket Raised and Chat bot data | Do churners raise more tickets / use the chatbot more? | Tickets: 1.5% vs 2.0% (no signal). Chatbot: 22.9% vs 9.6% (signal, but see #11) | PARTLY |
# MAGIC | 6 | 29-Oct | moengage data | Which app screens come before churn? | Headline 96% vs 10% was circular (window ran to pickup). With the window ending before the return request: return screen 58.9% vs 9.8% over 2 months | PARTLY (notebook code still anchors on pickup date) |
# MAGIC | 7 | 29-Oct | avg monthly rental | Unit economics | Avg monthly rental Rs 1,658 (Apr-Sep 2026); CAC + ops recovered in about 2.1 months | WORKED (cell 2 divides by rows, not users) |
# MAGIC | 8 | 2-Nov | churn_by_lockin_timing | Split churn into exits before lock-in vs at lock-in end | Experience drives early exits (first-week ticket +5.2 pp); product and price drive exits at lock-in end (recliner +16.4 pp) | DROPPED as a model feature |
# MAGIC | 9 | 2-Nov | return_reasons_x_drivers | Do return reasons differ by lock-in timing, category, plan? | At lock-in end: need over 28.1%, price 15.3%, swap 11.2%; before: need over 22.5%, quality 4.4%; plan and channel barely change the mix | WORKED |
# MAGIC | 10 | 11-Nov | churn_model_table (history) | Customer-month model, all features: which predict a return / full exit in 30 days? | PR-AUC 0.205 (any) / 0.174 (exit). Timing leads: plan end, paid-until, item age; risk peaks at 3-12 months tenure | WORKED |
# MAGIC | 11 | 12-Nov | churn_model_table (recent) | Same, Aug-Sep 2026 with app + chatbot features | PR-AUC 0.278 / 0.236. App block +0.082; chatbot +0.0045; concerns +0.002. App return-flow leakage checked: none | WORKED (app); NO SIGNAL (chatbot, concerns) |
# MAGIC | 12 | 12-Nov | churn_model_moengage (early versions) | App features only, weekly then monthly snapshots, 30-day label | Rejected by design: churn should be dated by pickup and measured within 3 months of joining | SUPERSEDED by #13 |
# MAGIC | 13 | 12-Nov | churn_model_moengage | Day 30 after joining: can app use predict full churn by day 90? | 23,241 customers, 10.3% churn. PR-AUC 0.229 (2.4x), ROC 0.645; top 10% = 26% precision, 27% recall. Without return pages: 0.188 (dues, renewal, shop lead) | WORKED (dues partly circular) |
# MAGIC | 14 | 12/13-Nov | Demo test (Part 1) | August joiners: who went to return pages and where are they now? | 16,134 joiners: 85.8% active, 11.8% fully churned. Return visitors 30.0% churned vs 0.6% for non-visitors | PARTLY (circular: churners must use the return pages) |
# MAGIC | 15 | 13-Nov | Demo test (early versions) | M1 / M2 return activity: before churn (moengage data pattern), all events, 60-day window | Replaced: windows ending at pickup were circular; user chose months after joining and a 90-day window | SUPERSEDED by #16 |
# MAGIC | 16 | 13-Nov | Demo test (Part 2) | Return activity before the decision in M1 / M2 / M3, churned vs not churned in 90 days | Did return events: churners 35% / 45% / 42% vs not churned 15% / 11% / 15%. Churn by first visit: M1 21.3%, M2 27.7%, M3 13.1%, none 5.1% | WORKED (225 late-pickup customers still counted as not churned) |
# MAGIC | 17 | 13-Nov | MoEngage events and churn | Merged `moengage data` + `Demo test` into one notebook. Churn now = churning request within 90 days (pickup may be later), which moves the 225 late-pickup customers to churned. New Section 4: the M1 / M2 / M3 comparison for all 26 app event families (heatmap, top families, churn by family use, signal time per family) | NOT RUN |
# MAGIC | 18 | 13-Nov | Return events M1-M2-M3 and churn | August joiners: do return events in M1 then M2 predict churn in M3 (days 61-90, customers still undecided on day 61)? Yes / no patterns and a number-of-events grid (0, 1-2, 3-5, 6+), total return events per month, and M1 -> churn in M2 for comparison | NOT RUN |
# MAGIC | 19 | 17-Nov | churn_feature_table_aug v1 -> v2 | 15-day label, August joiners: what do app features alone give once days since joining and renewal are removed? | PR-AUC 0.148 -> 0.084, ROC 0.765 -> 0.675; top 10% 10.1% precision / 40% recall. Without dues: identical | DECREASE, by decision (app behaviour only) |
# MAGIC | 20 | 18-Nov | churn_feature_table_aug v3 -> v4 | Fewer, non-overlapping columns: events + days since last for return flow and dues (v3 period counts never run) | PR-AUC 0.084 (unchanged with a third of the columns), ROC 0.680, top 5% 13.3%, top 10% 10.6% | NO CHANGE (simpler model, same result) |
# MAGIC | 21 | 19-Nov | churn_feature_table_aug v5 | Does the deepest return step reached (before submission) raise precision? | Same run: PR-AUC 0.084 -> 0.104 (gradient boosting), 4-fold 0.090 -> 0.106, better on 4 / 4 folds; logistic regression +0.007; top 5% 13.5% -> 15.2%; top 10% flat at ~10.6%. Depth is the largest LR weight (35%) | WORKED (small gain, top of the list only) |
# MAGIC | 22 | 19-Nov | churn_feature_table_aug | How many churners did return events before their request? | 2,178 churners: 1,469 (67.4%) yes; 709 (32.6%) no, of which 638 only in the request session and 71 none at all | WORKED (sets the ceiling for app-based ranking) |
# MAGIC | 23 | 19-Nov | local test (warehouse pull) | Would the scoring day as a feature help the 15-day model? | 4-fold PR-AUC 0.090 -> 0.135 (baseline) / 0.106 -> 0.139 (with depth); top 5% ~19% | NOT ADDED (not app behaviour; open decision) |
# MAGIC | 24 | 19-Nov | churn_feature_table_aug (funnel cell) | Where in the return flow can churners still be saved? | 16,127 August joiners: opened return screen 5,969 -> items 4,231 -> reason 3,991 -> retention pitch 3,981 -> declined offers 3,768 -> submitted 3,065. 95% of churners see the pitch; only 168 (4.2%) of pitch viewers accept an offer (churn 22.6% vs 53.4%). 703 declined but did not submit (12.2% churn); 1,081 submitted but did not churn | WORKED (focus: retention pitch, then post-decline follow-up) |
# MAGIC | 25 | 19-Nov | churn_feature_table_aug v6 (optional block, switch USE_SERVICE_REQUESTS) | Do service requests (product concerns: submitted, open, service required, replacement, reopened, days since last) raise precision? | Alone no signal (90-day churn 12.2% with a concern vs 13.8%). In the model: 4-fold PR-AUC 0.106 -> 0.112 (gradient boosting), 0.097 -> 0.105 (logistic regression), 4 / 4 folds; top 5% 15.8% -> 16.2%, top 10% 11.3% -> 11.6% (after the 19-Nov fix: a concern cancelled after submission counts as closed). A concern LOWERS risk for return-flow visitors (visit 1-7 days ago: 9.9% with a concern vs 15.7%) | WORKED (local test; confirm on the notebook run) |
# MAGIC | 26 | 19-Nov | local test (churn_feature_table_aug data) | Does return-flow use in M1 -> M2 -> M3 add precision? | Descriptive: M1-M2-M3 users churn 29.9% in the next 15 days at day 75 (vs 4.7% no use), but M3-only is 25.8%. Model: pooled PR-AUC +0.024, within-day +0.000 once the scoring day is in; measured backwards from the scoring day +0.000. The month flags reveal the scoring day (M3 only visible on day 75) | NO SIGNAL (beyond recency + scoring day); not added |
# MAGIC | 27 | 19-Nov | churn_feature_table_aug v7 (3 optional blocks) | Days since joining, checkout facts, upsell orders: do they raise precision without lowering any other metric? | 4-fold, gradient boosting, vs v6: PR-AUC 0.112 -> 0.188, within-day PR-AUC 0.108 -> 0.138, ROC 0.693 -> 0.780, top 5% 16.2% -> 20.1%, top 10% 11.6% -> 13.5%; held-out PR-AUC 0.199; no-harm check: every metric equal or better, both models. Lock-in ends ~day 91 for 99.6% of joiners. User's 20-Nov run confirmed: held-out PR-AUC 0.199, ROC 0.785, within-day 0.136, no-harm check passed | WORKED (confirmed on the notebook run) |
# MAGIC | 28 | 20-Nov | churn_feature_table_aug v7.1 | Double-check of every order rule: are cancelled orders / items / upsells handled correctly? | Fixed: orders, items and upsells now count on scoring day S only if not cancelled before S (dates from state_transitions ORDER / ITEM); before, today's state was used (490 upsells, 46 joining orders and 362 joining items were cancelled after placing). Delivery slot, early delivery and autopay flags dropped (no signal). 4-fold gradient boosting PR-AUC 0.188 -> 0.187, within-day 0.138 -> 0.137 (noise); still better than v6 on every metric | WORKED (correctness fix, local test) |
# MAGIC | 29 | 20-Nov | churn_feature_table_aug (event screen cell) | Which MoEngage events separate churners from non-churners (before the scoring day), and do they add to the model? | ~320 events screened, split by return-page use. Shortlisted families tested on top of v7.1 (4-fold within-day PR-AUC, LR / GB): autopay-renewal +0.005 / +0.005, tenure extension +0.006 / +0.003, shopping +0.004 / +0.004 (kept); product-issue pages, UNLMTD, app opens, app-review prompt ~0; SMS Sent tracks the tenure calendar (within-day 0/4 folds) | WORKED (3 families kept) |
# MAGIC | 30 | 20-Nov | churn_feature_table_aug v8 (app behaviour block) | Add autopay-renewal, tenure-extension and shopping events | 4-fold gradient boosting vs v7.1: PR-AUC 0.187 -> 0.201, within-day 0.137 -> 0.151, ROC 0.781 -> 0.791, top 5% 20.1% -> 21.0%, top 10% 13.4% -> 13.8%; held-out PR-AUC 0.202; 4/4 folds, no metric worse. Block value on top of all others: +0.014 PR-AUC, +0.014 within-day. Same table shows service requests and upsell orders now add ~0 on top of the rest. User's 20-Nov run confirmed (data to 19-Nov, 4-fold GB): PR-AUC 0.203 vs 0.192 without the block, within-day 0.150 vs 0.136, ROC 0.793 vs 0.784; held-out PR-AUC 0.211 | WORKED (confirmed on the notebook run) |
# MAGIC | 31 | 20-Nov | churn_feature_table_aug v8.1 | Track precision, recall and accuracy (top 5% / 10% flagged) with PR-AUC and ROC-AUC for every version | Added to held-out, 4-fold, per scoring day, no-harm check, block-value table and run log. Every version recomputed on the same data: see the metric tracker in section 2. Accuracy of always saying 'no churn' = 97.23%, so accuracy is read only as up / down between versions | TRACKING (no model change) |
# MAGIC | 32 | 20-Nov | churn_feature_table_aug v9 (review fixes) | External review: labels before pickups, eligibility from the eventual decision, concern status, join_items, selection on test customers, data availability, 16-day window, rounding | Verified: request->FULL pickup lag p50 6d / p99 24d (~79 positives missing, 70 on day 75); 55 concern rows wrong; join_items 0 rows affected; MoEngage 0.6% late. Fixed all. Like for like (no wait, same rows): 4-fold GB PR-AUC 0.201 -> 0.194, within-day 0.151 -> 0.146, top 10% precision / recall 13.8% / 49.8% -> 13.3% / 49.4% (v8 optimism removed). Selection check: training-only choices 0.191 vs 0.194, key blocks kept in every fold. With the 30-day wait only days 15-60 are final (46,713 rows): GB PR-AUC 0.083, not comparable; day 75 final by ~28-Dec | WORKED (correctness; numbers re-based) |
# MAGIC | 33 | 23-Nov | churn_feature_table_aug v9 (user's run, data to 22-Nov) | Official v9 numbers and why they dropped | 4-fold on final rows (days 15-60, 50,950 rows, 1.7% churn): LR all blocks PR-AUC 0.098 / within-day 0.112 / ROC 0.715 / top 10% precision 6.8% recall 40.6% accuracy 89.68%; GB 0.094 / 0.106 / 0.714 / 6.5% / 38.4% / 89.61%. Vs v8.1 GB: 0.203 / 0.150 / 0.793 / 14.0% / 49.7% / 89.98%. Same scoring days, held-out: day 15 0.053 = 0.053, day 30 0.110 -> 0.121, day 45 0.084 -> 0.099; the drop is day 75 (PR-AUC 0.346) and most of day 60 not final yet. Selection check: 0.094 vs 0.094 | RE-BASED (same quality on the same days; full comparison after ~28-Dec) |
# MAGIC | 34 | 24-Nov | churn_feature_table_aug v10 (second review) | Six loopholes: later-exported submission erasing steps, eligibility ignoring swaps / purchases / relocations and never-placed returns, biased validation (shortlist, availability, mutable out-of-time), unresolved returns as negatives, concern filters over full history, reporting on fold 0 + early guard + odds wording | All six legitimate and fixed. Measured impact small: 3 late-exported submissions, 28 fewer eligible rows, label flips after the 30-day wait 1 of 37,322, 1 unresolved full return, 0 deleted concerns. Same data v9 vs v10: LR 0.102 = 0.102, GB 0.097 -> 0.100 (noise). Honest in-fold selection 0.089 vs full 0.100 (unstable while days 60-75 are not final) -> 0.100 is an upper estimate until the frozen out-of-time test (~January) | WORKED (correctness, no score change) |
# MAGIC | 35 | 24-Nov | churn modeling/churn_15d (6 notebooks) | Make the 15-day model notebook manageable while tracking every change | churn_feature_table_aug (33 cells, 1,572 code lines) split into config (2 cells) / features (15) / model (5 cells, 95 lines; run this) / validation (15) / history (change log, every logged run with all metrics, feature dictionary) / analysis (6). Each run of churn_15d_model logs baseline, reference and current with PR-AUC, within-day PR-AUC, ROC-AUC and top 5% / 10% precision, recall, accuracy (4-fold and held-out) to churn_15d_run_log.csv. Same scores as v10 (LR 0.102, GB 0.100). Old notebook kept as archive | DONE (structure, no model change) |
# MAGIC | 36 | 25-Nov | local test on churn_15d v10 data (Aug final rows, data to 23-Nov) | Would another model score higher? | Nested CV (settings tuned inside training folds): LR current 0.102 (top 10% P/R 7.0%/41.2%); LR tuned / + never-recency / + interactions 0.102-0.104; HGB tuned 0.103; LightGBM tuned 0.103; Random Forest 0.098; Extra Trees 0.093; LR+boosting rank ensemble 0.106 (within-day 0.117, ROC 0.723) but top 10% precision/recall slightly lower (6.8%/40.2%). All differences smaller than the fold spread (0.005-0.011) | NO SIGNAL (model is not the bottleneck) |
# MAGIC | 37 | 25-Nov | local test (same data) | Do item-state features add signal? Renewal/overdue state, partial returns and items held, service journeys (settlement, replacement, relocation, swap), delivery friction, as of S | Real descriptively (open settlement 9.0% vs 1.6% churn; items under return request 6.4%; item overdue 3.6%) but rare (125-852 rows of 51,918); added to the model each changes PR-AUC by -0.004..+0.003 with mixed folds | NO SIGNAL now (re-test with more data and day 75) |
# MAGIC | 38 | 25-Nov | local test, July + August joiners (v10 code, data to 24-Nov) | Does more training data help? | Same August test rows: adding July joiners to training lifts HGB PR-AUC 0.101 -> 0.114, within-day 0.109 -> 0.120, ROC 0.719 -> 0.736, top 5% P/R 10.8%/31.3% -> 11.4%/33.1%, top 10% P/R 6.9%/39.9% -> 7.3%/42.1% (all 9 metrics up, 4/4 folds); LR 0.103 -> 0.111. Out-of-time (train July, test August): HGB 0.115, ROC 0.737. July + August 4-fold with day 75: HGB PR-AUC 0.207, ROC 0.800, top 10% P/R 13.0%/52.2% | WORKED (biggest lever: data, not model) |
# MAGIC | 39 | 25-Nov | churn modeling/churn_15d (3 notebooks) | Fewer files, and a way to trust the code without reading it | 6 notebooks + CSV run log + per-run feature-table CSV replaced by churn_15d_model (settings, data and features, 13 sanity checks, results; logs 11 numbers per run to MLflow), churn_15d_checks (optional: feature groups, event screen, block values, selection and out-of-time checks, charts, one-off findings; runs the model without logging) and churn_15d_history (MLflow scores, change log, feature dictionary). One switch for blocks (CURRENT_BLOCKS). Local test: feature table and every score identical to v10 (LR PR-AUC 0.102, ROC 0.717, top 10% P/R 7.0%/41.2%); 13/13 checks PASS. Old notebooks and run log backed up to git (source only); run log also attached to the v10 MLflow run | DONE (no model change) |
# MAGIC | 40 | 26-Nov | churn_15d_model v11 (local test, Aug and Jul+Aug joiners) | External review: scores every 15 days miss warning signs between checkpoints, a last-minute catch counts like an early one, days 0-14 and day 90 uncovered; would a 90-day model help? | Weekly scoring days 14-84, same 15-day horizon, same number of calls (Jul+Aug, 2,974 churners): churners warned >= 7 days ahead 18.9% -> 24.3%, median notice 6 -> 8 days, churners reached 41.7% -> 41.0%; precision / recall per scoring day unchanged (+-1-2 points); day-90 requests (5% of churners) now covered. Day 7 weak (2% of calls reach a churner), left out. 90-day model on July joiners: ROC 0.61 vs 0.60, not added. New alert-simulation table in results + MLflow | WORKED (earlier warning, not more churners) |
# MAGIC | 41 | 01-Dec | churn_15d_model v12 (local test, Aug and Jul+Aug, weekly scoring) | Can return attempts (cancelled return requests, accepted retention offers), payment health (autopay, failed / expired rent payments) or chatbot intents raise precision on top of v11.1? | Payment health: gradient boosting better on 4/4 folds on both datasets, PR-AUC +0.003-0.004, ROC +0.005-0.010, top 10% recall +0.3-0.6 pts; logistic regression neutral to mixed. Return attempts: too rare (0.2-0.4% of rows), mixed. Chatbot: mixed (data only from 19-Aug). Payment health added as v12 (exit test: remove if the live no-harm line shows WORSE); the other two kept in git (churn_15d_notebooks/tested_not_added) | PARTLY (payment health small gain; 2 blocks NO SIGNAL; chatbot re-test with Sept joiners) |
# MAGIC | 42 | 01-Dec | churn_15d_model v12 (user's run, data to 30-Nov) | Does payment health hold up on live data? | Same data as v11.1 (119,197 rows): gradient boosting (best) PR-AUC 0.144 -> 0.141, within-day 0.172 -> 0.169, top 5% precision 14.8% -> 14.2%, top 10% 9.4% -> 9.3%; 1 of 4 folds better; logistic regression slightly better. The local gain was noise. Removed (v12.1 = v11.1), code in git tested_not_added | NO SIGNAL (removed) |
# MAGIC | 43 | 02-Dec | local strict test (Jul+Aug, data to 30-Nov, harness reproduces live v11.1) | External review: do return-flow dynamics raise precision (recent 7/14/30-day counts, spike in the last 7 days, recent depth / latest step, active days and gap between visits)? | Noise of random features +-0.0005 within-day. Best: visit pattern +0.0011 (LR) / +0.0009 (GB), 9/12 folds, but out-of-time -0.0026 (GB); others <= +0.0009 and out-of-time negative. None passed the rule (both models, >= 9/12 folds, > 2x noise, out-of-time better) | NO SIGNAL (existing recency + depth features already carry it) |
# MAGIC | 44 | 02-Dec | churn_15d_model v13 | Train on July + August joiners (MoEngage covers July from 27-Jun)? | Same August test rows, data to 30-Nov: gradient boosting PR-AUC 0.144 -> 0.153 (7/8 folds), within-day 0.171 -> 0.181, ROC 0.757 -> 0.769, top 5% precision 14.5% -> 15.0%, top 10% recall 44.7% -> 46.0%; logistic regression +0.007 (8/8). Full Jul+Aug run: 305,859 rows, GB PR-AUC 0.200, 13/13 checks. Uploaded as v13 | WORKED (more data beats more features) |
# MAGIC | 45 | 02-Dec | local tuning test (v13 data, Jul+Aug to 30-Nov) | Do other model settings raise the scores? | Selected on July only, confirmed on August: best July setting (min 200 per leaf) PR-AUC 0.1530 -> 0.1523 on August (3/8 folds), out-of-time -0.003; bigger trees and higher learning rate worse; LR C irrelevant | NO SIGNAL (current settings kept) |
# MAGIC | 46 | 03-Dec | local strict test (v13 data, Jul+Aug to 30-Nov) | Do Kapture support tickets (matched by phone / email) add signal? | Match: all cohort customers unique; 38% have a ticket. Descriptive: any ticket 2.85% vs 2.66% churn; silent churners no more likely to have tickets; return-intent tickets 9.8% vs 2.6% (1.1% of rows); among return-page visitors a ticket LOWERS churn (6.1% vs 8.7%). Model: both models 9/12 folds, OOT +0.002, within-day +0.0009 (bar 0.0010) | NO SIGNAL (near-miss; return-intent tickets useful as a business alert) |
# MAGIC | 47 | 03-Dec | local strict test (v13 data, Jul+Aug to 30-Nov) | Do SurveySparrow NPS answers add signal? | 51% of joiners answered; detractors churn 3.3% vs promoters 2.6%; churners answer as often as stayers; strict test within-day -0.0003..+0.0002, 5-8/12 folds = noise | NO SIGNAL |
# MAGIC | 48 | 02-Dec | churn_15d_oot_test (new notebook; local harness on data to 01-Dec) | Out-of-time: trained on July + August joiners, does the model hold on September / October joiners? | Test rows exist only for days 14-42 (Sep: 52,636 rows, 670 churners; Oct: day 14 only). Gradient boosting pooled on the same day mix: PR-AUC 0.090 in-time vs 0.093 test (90% 0.078-0.111), ROC 0.718 vs 0.744, top 10% precision 5.2% vs 5.8%, lift 4.0x vs 4.5x; per day holds or better on days 14-35, day 42 lift lower (49 churners, noisy); calibration predicted vs actual within 0.1-0.2 points. Simple rule on the test: PR-AUC 0.065 | WORKED (holds out of time on early days; re-run for later days in Dec / Jan) |
# MAGIC | 49 | 03-Dec | local strict test, 45-day target (Jul+Aug, data to 30-Nov) | Do onboarding features predict churn within 45 days of joining? | 45-day churn 3.2% of joiners; model PR-AUC 0.085, top 10% precision 6.0%. Onboarding tickets / delivery friction / first-week service requests: no gain (LR slightly worse); they mark committed customers (lower churn). Reasons for day 14-45 churners: moving other city 33%, low usage 15%, moving within city 11%, quality 5% | NO SIGNAL |
# MAGIC | 50 | 03-Dec | local 45-day model (Jul+Aug, data to 30-Nov; target = request between scoring day 14-42 and day 45) | New features from the 45-day churner profile: help / exit admin pages, address page, engagement pages (renewal browse, VAS, invoices, refunds), product mix at joining (appliance / mattress-bed / categories), return / service tickets | Strict test: all groups together PASS for both models (LR within-day +0.0063, 9/12 folds; GB +0.0110, 10/12; out-of-time +0.009 / +0.004); product mix and engagement pages carry it. Final (LR, 47 features): PR-AUC 0.0846 -> 0.0934, ROC 0.747 -> 0.759, top 10% precision 5.96% -> 6.30%, recall 38.0% -> 40.2%; top 1% precision 20.9%; day-14 single score top 1% 19.8%; calibrated | WORKED (first passing feature set since 20-Nov; for the 45-day target) |
# MAGIC | 51 | 03-Dec | local 45-day profile (Jul+Aug, data to 30-Nov) | Who leaves within 45 days of joining, and why? | 892 leave on days 14-45 (2.6% of those active on day 14), 201 on days 0-13. Stated reason (days 14-45): moving to another city 33%, within the city 11%, need over 16%, cost (price, billing, buying own) 13%, product didn't work out 7%, no reason 20%. Delivery / service problems no more common than for stayers (2.7% vs 2.6% leave); chasing an open service request 3.8-4.0% vs 2.6%. Days 0-13 = bad start: product / service problem 40% vs 16% of stayers. Mattress- / bed-only basket 5.7% vs 2.2%. items.tenure_in_months / tenure_in_days are rewritten at exit: never use as features. The weekly 15-day scores cover this horizon, so no separate 45-day model | WORKED (descriptive) |
# MAGIC | 52 | 03-Dec | local, v13 out-of-fold scores (Jul+Aug, data to 30-Nov) | Can precision rise just by how the call list is cut (recall may drop)? | Riskiest 10% of each scoring day 11.5% precision (recall 42.6%) -> one cutoff over all days: riskiest 2% 31.7% (23.4%), riskiest 1% 40.1% (14.8%), riskiest 0.5% 47.8%; 90% intervals 30.5-32.9% / 38.5-42.1%; out-of-time (train July, test August) 24.0% / 31.6%. Per-day cutting forces calls onto day-14/21 customers who rarely leave. LR + GB average: no gain | WORKED (decide 1% or 2%) |
# MAGIC | 53 | 03-Dec | local strict test (12 folds, judged on riskiest-2% precision, one cutoff) | Do the behaviours from the churner-vs-stayer comparison raise precision: FAQ / dispute, buy-out pricing, renewal offers, bundle break, autopay switched off, refunds list, renewal tenure / summary, autopay accepted, plan merge, care add-on? | Noise of random features about 0.09 points. Alone only bundle break passes. All 10 together pass for both models: riskiest 2% +0.7-0.9 points (31.6% -> 32.4%), riskiest 1% +0.9-1.4, PR-AUC +0.0055, out-of-time riskiest 1% +1.3-1.4. The best 4 (renewal commitment, bundle break, buy-out pricing, autopay switched off; 8 features) do as well as all 10. How: 945 of 6,118 top-2% calls swap; out go return-page visitors who are renewing, buying out or splitting a bundle (15.9% churn), in come customers with autopay switched off (20.8%) | WORKED (small) -> v14 |
# MAGIC | 54 | 02-Dec | churn_15d_model v14 (user's run, data to 01-Dec) | v14 = v13 + account actions block (8 features); metrics now include riskiest 1% / 2% precision and recall | PR-AUC 0.2006 -> 0.2085 (+0.0063 on the same data, no-harm pass), ROC 0.802, within-day 0.177, riskiest 1% precision 41.9% (recall 15.4%), riskiest 2% 33.1% (24.2%), riskiest 5% 21.0%, riskiest 10% 13.9% / 51.0%. Local run beforehand: 13/13 checks PASS, every metric equal or better, 4/4 folds both models | WORKED (live) |
# MAGIC | 55 | 03-Dec | churn_15d_oot_test v14 (user's run, data to 02-Dec; logs to MLflow churn_15d_oot_experiment) | Out-of-time, like for like: trained on July + August joiners, does the model hold on September joiners on scoring days 14-35? | Same 4 fold models score both sides (test customer -> model of its user_id % 4 group); same features, settings, eligibility, label rule, scoring days; pooled in-time rows sampled without replacement to the test's exact day mix (31.6 / 28.9 / 23.2 / 16.4%). September: PR-AUC 0.103 vs 0.088 in-time, ROC 0.740 vs 0.713, riskiest 1% precision 20.9% vs 19.3%, riskiest 2% 15.5% vs 14.5% (recall 24.1% vs 22.7%). Local run: per scoring day 19 of 20 checks inside the test's 90% interval, none lower. October joiners not testable until their rows are final (January). Supersedes row 48 | WORKED (holds) |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Method lessons (mistakes found and fixed)
# MAGIC
# MAGIC | # | Lesson | Where it bit | Fix |
# MAGIC |---|---|---|---|
# MAGIC | L1 | **A window that ends at the pickup is circular**: it contains the return request itself | moengage data (96% vs 10%); Demo test Part 1 (97% of churners) | end the window before the request that led to the churn; count only earlier visits |
# MAGIC | L2 | **Do not cut at the first return request**: customers place and cancel requests | Demo test: 327 August joiners placed 2+ requests, 252 cancelled one | cut at the request behind the FULL pickup (churn view transaction_id = returns.id, 100% match) |
# MAGIC | L3 | **Every rate needs a comparison group** | tickets notebook (churners only) | add stayers over the same period |
# MAGIC | L4 | **Pooling plan lengths hides effects** | Churn Analysis | split 1-month vs 3+ month plans (v2) |
# MAGIC | L5 | **Count customers, not rows** | avg monthly rental cell 2 | divide by distinct users |
# MAGIC | L6 | **A month must only count customers still undecided** | Demo test M2 / M3 | customers measured = not yet placed the churning request when the month began |
# MAGIC | L7 | **Data that starts late cannot be ranked in old months** | chatbot (19-Aug-2026), app (27-Jun-2026) empty in the history run | recent run / cohorts from 27-Jun |
# MAGIC | L8 | **Some SMS date columns are not filled** | return_items.fulfillment_date / cancelled_at; NPS fur_id case; items.payment_details overwritten | read state_transitions, upper-case ids, take checkout facts from orders |
# MAGIC | L9 | **Label completeness**: outcomes need time to happen | 90-day label for late-August joiners | keep a safety margin; say how many have not reached day 90 |
# MAGIC | L10 | **A label is only final once its outcome can be seen**: churn = FULL pickup, which comes a median 6 days (p99 24) after the request | v1-v8 of churn_feature_table_aug | wait 30 days after the window (LABEL_BUFFER_DAYS); decide who is scored only from what is known on the day |
# MAGIC | L11 | **Choosing features on all customers inflates 4-fold gains** | event screen, block choice | re-make every choice inside each fold (selection check) and test on a later cohort (out-of-time cell) |
# MAGIC | L12 | **Every as-of rule must apply to every input**: export time, item exits, request placement, deletions | v9 eligibility and step suppression | decide everything from what had happened AND been recorded before the scoring day |
# MAGIC | L13 | **A clean later-cohort test needs a frozen model and labels as known at the training date** | v9 out-of-time cell | dated snapshot + frozen spec; training labels recomputed as of the cut-off; test rows scored after it |
# MAGIC | L14 | **Automatic checks of the output are easier to trust than reading the code** | the 6-notebook split (24-Nov): too many files, code hard to validate | one model notebook with 13 PASS / WARN / FAIL checks (future data, raw recount, label rules, folds, single-feature give-away, shuffled labels); a FAIL blocks MLflow logging |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Notebook index (folder: churn modeling)
# MAGIC
# MAGIC | Notebook | What it is | Status |
# MAGIC |---|---|---|
# MAGIC | MoEngage churn presentation / churn_feature_table_aug | 15-day churn model, August joiners, scored on days 15-75; change log + automatic run log (churn_feature_table_aug_run_log.csv) | ARCHIVED 24-Nov (replaced by churn_15d) |
# MAGIC | MoEngage churn presentation / churn_feature_table_aug (backup 19-Nov before return depth) | v4 copy with its outputs | BACKUP |
# MAGIC | Return events M1-M2-M3 and churn | Return events in consecutive months -> probability of churning in M3; events per month | ACTIVE, built 13-Nov, NOT RUN yet |
# MAGIC | MoEngage events and churn | Merged app-event notebook: Section 1 = moengage data (unchanged); Sections 2-3 = Demo test; Section 4 = all 26 event families in M1 / M2 / M3 | ACTIVE, built 13-Nov, NOT RUN yet |
# MAGIC | Demo test | August joiners: status today, return activity in M1 / M2 / M3 before the decision, signal time, 5 charts | MERGED into MoEngage events and churn (kept until checked) |
# MAGIC | churn_model_moengage | Day-30 early churn model, app features only, ranking + precision / recall | ACTIVE, run 12-Nov |
# MAGIC | churn_model_table | Customer-month model table (all features), history and recent modes, ranking, block test | ACTIVE, run 12-Nov (recent) |
# MAGIC | early_churn_drivers_v2 | Early churn drivers by plan, like-for-like tests, old appliances | DONE, run 22-Oct |
# MAGIC | return_reason_classifier_v2 | Return reasons into 13 groups | DONE, run 22-Oct |
# MAGIC | return_reasons_x_drivers | Return reasons by lock-in timing, category, plan, channel | DONE |
# MAGIC | churn_by_lockin_timing | Exits before vs at lock-in end | DROPPED (no saved output) |
# MAGIC | moengage data | Churned vs active app screens, M-1 / M-2 before pickup | MERGED into MoEngage events and churn, Section 1 (kept until checked; code still uses pickup date) |
# MAGIC | Ticket Raised and Chat bot data \| Churn | Tickets and chatbot use of churners | PARTLY (no comparison group in the notebook) |
# MAGIC | avg monthly rental | Average monthly rental, unit economics | DONE (cell 2 divides by rows) |
# MAGIC | Churn Analysis | First early churn drivers notebook (order level) | SUPERSEDED by early_churn_drivers_v2; cells 15-44 are old leftovers |
# MAGIC | Return Cancellation Reasons | Why customers cancel return requests; renewal coupons | NOT RUN (no saved output) |
# MAGIC | Rental Churn \| EDA | Exploration of the churn view | SCRATCH |
# MAGIC | return_reason_classifier | Older copy of the classifier | SUPERSEDED (duplicate) |
# MAGIC | return_reason_classifier 2026-10-22 10:20:57 | Older copy of the classifier | SUPERSEDED (duplicate) |
# MAGIC | churn_15d / churn_15d_model (+ churn_15d_checks, churn_15d_history) | 15-day churn model (v14 since 01-Dec): run churn_15d_model (settings, features, 13 sanity checks, results; logs 15 numbers per run to MLflow churn_15d_experiment); churn_15d_checks = optional deep checks; churn_15d_history = scores of every run, change log, feature dictionary | ACTIVE, 3 notebooks since 25-Nov |
# MAGIC | MoEngage churn presentation / churn_feature_table_aug | the pre-split notebook (v1 to v10) | ARCHIVED 24-Nov |
# MAGIC | churn_15d / churn_15d_oot_test | Out-of-time test of the current model: train July + August joiners, test September joiners on scoring days 14-35, like for like; logs the same metric names (test) plus intime_ and gap_ to MLflow churn_15d_oot_experiment | ACTIVE, since 03-Dec |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Open items and next ideas
# MAGIC
# MAGIC ### Open items (known gaps)
# MAGIC | # | Item | Notebook |
# MAGIC |---|---|---|
# MAGIC | O1 | DONE 13-Nov in MoEngage events and churn: churn = churning request within 90 days, so the 225 late-pickup customers are churners (Demo test still has the old rule) | MoEngage events and churn |
# MAGIC | O2 | Late-August joiners have not reached day 90 (7,787 of 16,134); rerun after 30-Nov for final numbers | Demo test |
# MAGIC | O3 | moengage data still anchors on pickup date (its comments say request date) | moengage data |
# MAGIC | O4 | Classifier layer 3 (embeddings, 0.7% of returns) never checked on the real endpoint | return_reason_classifier_v2 |
# MAGIC | O5 | Churn Analysis cells 15-44 are stale; two classifier copies are duplicates | Churn Analysis, classifier copies |
# MAGIC | O6 | Non-payers (overdue, not returning) sit outside both churn labels; a third label is a team decision | churn_model_table |
# MAGIC | O7 | Return Cancellation Reasons has never been run | Return Cancellation Reasons |
# MAGIC
# MAGIC ### Next ideas (from the notes in Demo test)
# MAGIC * Customers with return events in M1 and M2 who then churn in M3: BUILT 13-Nov (Return events M1-M2-M3 and churn).
# MAGIC * M1 / M2 for other event families: BUILT 13-Nov for all 26 app families (MoEngage events and churn, Section 4); the chatbot is still to do.
# MAGIC * Timelines after the first return visit: group customers by what they did next and look for combinations of features
# MAGIC   that lead to churn.
# MAGIC * Days since joining / scoring day in the 15-day model: tested 19-Nov (PR-AUC up to 0.139), not added. Decide whether
# MAGIC   a non-app feature is allowed.
# MAGIC * Score more often than every 15 days (for example weekly), so a recent return visit is closer to the scoring day.
# MAGIC * Retention pitch: only 4.2% of pitch viewers accept an offer, while 95% of churners pass through it. Test better offers / targeting at the pitch, and a follow-up for the 703 who declined and did not submit (funnel cell, 19-Nov).
# MAGIC * Service requests and upsell orders add ~0 once every block is in (value-of-each-block table, 20-Nov): test switching them off with the no-harm check.
# MAGIC * Next feature ideas (20-Nov): initial plan length from the checkout plan record; payment / autopay mandate status and days overdue; product mix at joining; delivery experience; chatbot and NPS; weekly scoring; validate on September joiners.
# MAGIC * (25-Nov) Train on July + August joiners (config: ACQ_FROM = 2026-07-01): all 9 metrics up with gradient boosting; add September as it matures. Re-test item-state features and the LR+boosting ensemble on the larger data.
# MAGIC * (03-Dec) Decide the call share for the retention team: riskiest 2% (about 550 calls a week, about 33% precision) or riskiest 1% (about 280, about 42%).
# MAGIC * (03-Dec) Re-run churn_15d_oot_test as data grows; add October joiners (TEST_MONTHS) once their first-35-day rows are final (January).
# MAGIC * (03-Dec) Within-city movers are 11% of day 14-45 leavers: test a relocation pitch when they open the return flow.
# MAGIC