# Churn modelling at Furlenco: handover knowledge (churn_15d_notebooks/)

Curated from the previous owner's working notes (16-Oct to 23-Dec-2026). Dates are 2026 unless stated. Numbers are as
recorded at the time. Where notes disagreed, the later one is kept and the change is noted.

## Start here

- **Current model: `churn_90d` v1-90d, frozen 21-Dec-2026.** For each new joiner, it scores the risk of a FULL return
  request by day 90. Scores are made at check-ins on days 15/30/45/60/75. The call list is the riskiest 10% of
  customers still active at each check-in, skipping anyone already called (policy C). The model is scikit-learn
  HistGradientBoosting with 61 features, trained on July-2026 joiners only.
- **Headline (riskiest 10%, policy C):** July out-of-fold 37.3% precision / 49.4% recall / PR-AUC 0.323. August holds:
  37.3% / 49.0% / 0.331. September 1-12 joiners: 37.5% / 50.3% / 0.343. The base rate is 13.2% of rows (July). Of the
  2,960 July churners, about 24% were caught 30+ days before they asked.
- **Status:** ready for a controlled trial, not for full rollout (advice of 21-Dec). The live scoring notebook/job is
  not built yet.
- **Next dated steps:**
  1. **~mid-Feb 2027, October holdout test.** October joiners will be final then. Score them with the FROZEN model file
     (`current_90d/frozen/gb_july_v1-90d.joblib`) and do NOT retrain first. Pre-registered metric: policy C @10% on
     October joiners. Expect precision of about 35%+, and live scores should match the test code 9 times in 10. Reference
     tolerance is ±0.2 pts / ±5 calls.
  2. **January-joiner trial.** Take the riskiest 10% with skip-already-called. A coin flip splits them: half are called
     and half are not, about 1,300 per arm. That size detects a 5-point drop about 74% of the time.
  3. **Early May 2027, trial read.** Success = the called arm leaves at least 5 points less than the uncalled arm.
- **Pointers:**
  - Business handover, Google Doc "Churn model handover: 90-day churn prediction":
    https://docs.google.com/document/d/1Cl5ri0drTpxalhMnW1XvudR5E7L5vJ7AzxP1gDO5rfM/edit
  - Code guide: `current_90d/HANDOVER.md` (scripts, frozen model, data layout).
  - Databricks folder `churn modeling`. It is still under the original owner's user folder and must be moved to a
    shared location. The live model notebooks are in `churn modeling/churn_90d/`.
  - Tracker notebook: `churn modeling/Features finding/00 Churn modeling tracker`.
  - Results log, Google Doc "Churn Model Tracker: 15-Day Churn Prediction" (id `1Tm0yNRzXNOn2e5aX9EJ-uOQokYS_bN40MvZx1fhCCL4`).
    It holds the 15-day/45-day era results, the ideas table and per-test sections.

## Definitions

| Term | Meaning |
|---|---|
| Churner (90d) | Customer whose FULL return request falls within 90 days of joining. The request is the one behind the first FULL pickup (`rental_churn_query`, `rnk = 1`, `transaction_type = 'return_item'`, `transaction_id = returns.id`, 100% match). The label is dated by the **request** (`returns.created_at`), not the pickup. |
| Joining day | First delivery/activation of a non-cancelled rental item. The MoEngage era starts 27-Jun-2026. |
| Checkpoint / scoring day S | Day after joining when a score is made. Features use only days 0..S-1. 90d: S = 15, 30, 45, 60, 75. Only customers still undecided (no request yet, items held, no open full return) are scored. |
| Label (90d) | `LABEL_TO_HORIZON = True`: request between S and day 90. |
| Caught N days early | Days from the first flagged checkpoint to the request day (request day minus first flag day). Example: asked on day 85, flagged on day 55 = caught 30 days early. It is NOT days after joining. Confirmed 17-Dec. |
| Asked before day 15 | Uncatchable churners. They stay in the recall denominator (July 114, Aug 103, Sep 1-12 45). |
| Calling policies | **A "every"**: call the riskiest 10% at every checkpoint, repeats allowed. **B "refill"**: skip anyone already called and refill the list to 10% with new customers. **C "skip"**: skip anyone already called, no refill. C is the chosen policy. |
| Precision / recall (customer) | Precision = caught churners / customers called. Recall = caught / ALL 90d churners. |
| Out-of-fold (OOF) | 4-fold split by `user_id % 4`. Each customer is scored by the model not trained on its fold. |
| Out-of-time (OOT) | Train on one cohort month, test on later months (July -> August, September). |
| 12-fold strict test | Used from 2-Dec to accept a feature. Folds = `user_id % 4` + 2 random 4-way splits. A null group of random features sets the noise level. Judged on the target metric (riskiest-2% precision from 2-Dec; within-day PR-AUC before that): the gain must be at least about 2x noise, with the folds mostly better (passes in the notes had 9-12/12; 7-8/12 failed), no other metric worse, and OOT (train July, test August) not negative. The earlier 4-fold rule (1-Dec) was within-day better in >=3/4 folds and no metric worse for the best model. |
| No-harm check | A new block must not make any of the tracked metrics worse for the best model, on the same data. |
| Early read | A month whose 90-day labels are not final yet (Sep 13-30, Oct, Nov at 17-Dec). It counts only returns asked so far. |
| Label wait `LABEL_BUFFER_DAYS` | Days after the label window ends before a row counts as final. **6 days** (set 7-Dec, confirmed final 21-Dec). |
| Within-day PR-AUC | Mean of per-scoring-day PR-AUC. It removes the "later days churn more" effect. Used in the 15d era. |
| Simple rule benchmark | `return_deepest_step*1000 - min(return_days_since_deepest, 999)`. Scored next to a random benchmark. |

## Model history

| Phase | Dates | Target | Why it changed | Key numbers |
|---|---|---|---|---|
| Customer-month table (`churn_model_table`) | 2-12 Nov | Any return / full exit in next 30 days, monthly snapshots since Jul-2024 | First broad 200+ feature catalogue | Test May-Oct: any return PR-AUC 0.204 (base 0.095), full exit 0.173 (base 0.067). Top cols: days_to_tenure_end_min, days_to_charged_till_max, days_since_return_cancelled. All 40 chatbot cols empty in training months |
| MoEngage-only (`churn_model_moengage`) | 12-13 Nov | FULL pickup days 30-90, one score at day 30 | App features can't be ranked in the history table | 23,241 customers, 10.31% churn; held-out PR-AUC 0.229 (2.4x), ROC 0.645, top 10% = 26% churners. Return-screen family = 0.104 of the 0.132 gain. Superseded: pickup-dated label |
| `churn_model_return_flow_dues` | 16 Nov | Request within 90d, scores at day 30/60 | Request-dated label; return flow + dues only | 21,229 customers, 16.3% churn; day 30 PR-AUC 0.206, day 60 0.233. Dues adds nothing once same-day return-flow overlap is removed |
| churn_15d v1-v14.1 | 16 Nov-7 Dec | Request in next 15 days (later 15-day window from each S) | Short actionable window; weekly grid from v11 | See table below. v14.1 live (6-day buffer): GB PR-AUC 0.229, top-2% 36.8% |
| churn_45d v15-v20 | 9-17 Dec | Request by day 45, 7-day windows | Request of 3-Dec to target churn within 45 days | v18 July: GB PR-AUC 0.082, top-2% 8.4%. Business yardstick (14-Dec): at riskiest 2% of rows, 15.6% of calls reach a 45-day leaver before they ask |
| **churn_90d v1-90d** | 17-21 Dec | Request between S and day 90 | 17-Dec: the 45d/7-day framing was judged wrong. The real question is how EARLY 90-day churners are caught | See "Results by month" |

### churn_15d version log (Aug cohort unless stated)

| Version | Date | Change | Result |
|---|---|---|---|
| v1-v3 | 16-17 Nov | Aug joiners, S = 15..75, 15-day label; return flow + dues period counts | LR PR-AUC 0.084 (3.4x), ROC 0.675; dues adds nothing |
| v4 | 19-Nov | Deepest return step reached (0-5) + days since | 4-fold HGB 0.090 -> 0.106 |
| v5/v6 | 19-Nov | Product concerns block (submitted, open at S, service/replacement, reopened) | HGB 0.106 -> 0.112 after the open-at-S fix |
| v7/v7.1 | 19-20 Nov | Days since joining, checkout facts, upsell orders (all as of S) | HGB PR-AUC 0.188, ROC 0.780, held-out 0.199 (confirmed live) |
| v8/v8.1 | 20-Nov | App behaviour block (autopay_renewal, tenure_extension, shopping families); 9 tracked metrics | 4-fold 0.203 live; best set = all blocks without upsell |
| v9 | 20-Nov | Uniform 15-day windows, 30-day label wait, eligibility, OOT snapshot | 1.7% churn rows; LR 0.098 (not comparable: day 75 gone) |
| v10/v10.1 | 24-25 Nov | Review fixes (as-of S everywhere); split, then consolidated into 3 notebooks + MLflow | LR 0.102. Nested-CV model families: none beat LR beyond noise |
| v11/v11.1 | 26-27 Nov | Weekly scoring days 14..84; random + simple-rule benchmarks | Live: LR 0.117, ROC 0.738; >=7 days notice 18.9% -> 24.3% |
| v12/v12.1 | 1-Dec | Payment health block | Live: worse for GB (0.144 -> 0.141). Removed |
| v13 | 2-Dec | ACQ_FROM 2026-07-01 (July + August) | Same Aug rows GB 0.144 -> 0.153 (7/8). Full: 305,859 rows, GB 0.200 |
| v14 | 2-Dec | Account actions block (renewal_commit, bundle_break, buyout_pricing, autopay_off; 8 features); top 1%/2% metrics | Live: PR-AUC 0.209 vs 0.202 same data; top-1% 41.9, top-2% 33.1 / recall 24.2 |
| v14.1 | 7-Dec | LABEL_BUFFER_DAYS 30 -> 6 | GB 0.229, top-2% 36.8% (not logged to MLflow: LOG_RUN stale False) |

15d OOT (train Jul+Aug, test September joiners' first 35 days, like-for-like, live 3-Dec): GB PR-AUC 0.103 vs 0.088
in-time, top-2% 15.5 vs 14.5; 13 of 20 days inside the 90% interval, 7 higher. Train July -> test August (7-Dec):
GB PR-AUC 0.155 vs 0.218 July 4-fold (August has no final rows on days 70-84).

### churn_45d versions (all superseded by 90d)

- v15 (9-Dec): CHURN_DAYS 45, scoring days 14..42, WINDOW 7. Local: LR PR-AUC 0.093, top1% 12.3% / 23.3%.
  Renamed to its own Databricks folder `churn modeling/churn_45d`. `churn_15d` was restored to v14.1 as the frozen
  15-day model.
- v16/v17 (9-Dec): first scoring day 7, then day 1, plus a per-day call budget `ALERT_SHARE_BY_DAY`. Rows on days 1/8
  are weak.
- v18 (9-Dec): scoring days 3,10,...,38. Rule set 9-Dec: July only in every score and doc.
- v19 (14-Dec): last window runs to day 45 (`LAST_WINDOW_TO_HORIZON`). July PR-AUC 0.079, top-2% 8.35.
- v20 (17-Dec): trained Jul-Sep, reported on July (`REPORT_MONTHS`). Added product mix + order-system events blocks.
  Top-10% precision 2.89% (v19 2.63).

## Decisions log

| Date | Decision | Reason |
|---|---|---|
| 2-Nov | Lock-in timing split (exit before vs at lock-in end) dropped as a model feature | Judged not helpful. Do not re-propose |
| 12-Nov | Window 90 days (not 120) for early churn | Kept despite a second wave at days 91-120 |
| 16-Nov | Label = return REQUEST date, not pickup date | Pickup lags the decision; the pickup-dated label is superseded |
| 16-Nov | Request-day events excluded from features | 92% of churners open return pages on the request day (circular) |
| 19-Nov | Drop every product concern with a SURVEY_RESPONSE_AWAITED -> CANCELLED transition | They are drafts, even if submitted later |
| 20-Nov | Track PR-AUC, ROC, within-day PR-AUC, P/R/accuracy at 5% and 10% for every change | Accuracy reported only as up/down (baseline ~97%) |
| 24-Nov | MLflow replaces CSV run logs; lean metrics only (numbered headline metrics, details as attachments) | 117 metrics per run were unreadable |
| 25-Nov | At most 3 notebooks per model (model / checks / history) | Too many files to validate |
| 26-Nov | Weekly scoring from day 14 (15d era) | 15-day grid missed signals between scores |
| 1-Dec | A block counts only after a LIVE same-data no-harm pass | Local +0.003 gains were noise (payment health) |
| 2-Dec | Train on July + August (v13) | More data, +0.009 PR-AUC on the same test rows |
| 2-Dec | Precision focus: lower recall accepted; operating point (call share) is the main lever | Top 2% one cutoff: 31.7% precision vs 11.5% at top 10% per day |
| 4-Dec | Age (credit-bureau) allowed to be tested | Approved for testing. It failed the precision rule (see below) |
| 7-Dec | LABEL_BUFFER_DAYS 30 -> 6 | Measured loss ~0.4% of leaver labels; the newest final week misses 7.5% |
| 9-Dec | July cohort only in every score/doc (45d era) | Kept for 90d training. v20 briefly trained Jul-Sep with July reporting |
| 14-Dec | Kept July-only training although the Aug check showed no overfit | Train Jul+Aug, test July: PR-AUC 0.081 -> 0.087 |
| 17-Dec | New definition: churn = FULL return asked within 90 days of joining; measure how early it is caught | The 45d/7-day framing was judged wrong |
| 17-Dec | "Caught 30/45 days" = flagged >= 30/45 days before the request | Confirmed with a worked example |
| 18-Dec | Train JULY only; test Aug-Nov | — |
| 21-Dec | LABEL_BUFFER_DAYS = 6 is final; do not re-raise the label-wait review point | Measured loss is small (see data traps) |
| 21-Dec | Policy C (skip already called) at 10% | Same catch as A with 55% fewer calls |
| 21-Dec | Model frozen for the October holdout; pre-registered metric policy C @10% on Oct joiners | Score October with the frozen file, not a retrain |
| 21-Dec | Not full rollout; controlled January trial | — |

## What worked / features kept (v1-90d)

`CURRENT_BLOCKS` in `churn_90d_model` = the v20 blocks minus order-system events. That is 61 features. The feature
dictionary is in `churn_90d_history`.

- **Return flow (core):** events per period, plus `return_deepest_step` (0-5: 1 screen, 2 proceed, 3 reason, 4
  retention pitch, 5 scratch-card/TTO "return" CTA or settlements/slot) and `return_days_since_deepest`. Days with
  'Return Success Page Opened' and 'Returns Scratch Card Scratched' are excluded (30% of scratch days have no return
  flow). Days-since-last already captures recency: last-7-day visitors churn 13.9% vs 5.8% for earlier-only visitors.
- **Dues events:** with the circular same-day return-flow overlap removed.
- **Product concerns (service requests):** alone no signal, but among return-flow visitors a concern halves churn.
- **Days since joining, checkout facts** (from `orders` on/before the joining day, not cancelled before S: items,
  payable, discount, share, volume, platform one-hot) and **upsell orders** (after joining, before S, not cancelled
  before S).
- **App behaviour:** autopay_renewal, tenure_extension and shopping families (count + days since).
- **Account actions (v14):** renewal_commit, bundle_break, buyout_pricing, autopay_off.
- **Product mix:** plutus PRODUCT_CONCERN categories within 3 days of joining (`mix_*` + `cat_<type>` for types with
  >=300 customers). It passed 12/12 on the 90d label. On the 45d target it passed only on "any time up to day 45"
  (LR top-2% +0.74 pts, 10/12).
- **Model:** GB (HistGradientBoosting). LR scores about the same (PR-AUC Jul/Aug/Sep 0.320/0.325/0.327 vs GB
  0.322/0.331/0.341), so choosing GB over LR inflated nothing. Inputs go through `prep`: days-since capped at 120, then
  log1p. Ranking uses a random tie-break with a fixed seed. Ties can be massive (82% of customers shared one score in
  the early 16-Nov model), and row order would otherwise fake lift.

## Tested and NOT used

| Idea | Date | Result |
|---|---|---|
| Dues on top of return flow (early) | 16-17 Nov | 80% of dues days are same-day as return flow. Identical PR-AUC without it |
| M1->M2->M3 month patterns | 19-Nov | Flags reveal the scoring day. Within-day +0.000 |
| Checkout sfd / early / autopay-eligible flags | 20-Nov | No signal. Dropped in v7.1 |
| Item-state probes (renewal overdue, partial returns, settlement/replacement/relocation/swap, delivery friction) | 25-Nov | No gain |
| Other model families (RF, ET, LGBM, tuned HGB, LR variants, LR+GB ensemble) | 25-Nov | None beat LR beyond noise. Ensemble 0.106 but lower top 10% |
| 90-day single model (15d era) | 26-Nov | ROC 0.61 vs 0.60. Not built then (revisited 17-Dec with checkpoints) |
| Payment health (gringotts mandates + rent payments) | 1-Dec | Local GB +0.003; live worse (0.144 -> 0.141). Removed. Code in `tested_not_added/` |
| Return attempts (cancelled requests, offer accepted) | 1-Dec | 0.2-0.4% of rows. Not added (`tested_not_added/`) |
| Chatbot menu clicks + handover | 1-Dec | Not added; data from 19-Aug only. Re-test idea with September joiners |
| Furbooks outstandings | 1-Dec | Cover only 7% of joiners |
| Recency variants (recent counts, last-7 share, latest step, active days/gap, decayed counts, rising/falling) | 2-Dec, 7-Dec | Best +0.001; OOT negative. Recency sample weights: no gain |
| Portfolio features | 2-Dec | Failed strict test |
| GB parameter re-tuning | 2-Dec, 17-Dec | No gain (Aug 0.1530 -> 0.1523; later +0.02 n.s.) |
| Kapture tickets (matched by phone/email inside SQL) | 3-Dec | 9/12 folds, within-day +0.0009 < 0.0010 bar. Return-intent tickets 9.8% vs 2.6% churn but only 1.1% of rows |
| SurveySparrow NPS | 3-Dec | Detractor 3.3% vs promoter 2.6% churn. Noise |
| Onboarding (ticket issues, delivery reschedules/awaiting stock, first-week concerns) | 3-Dec | No gain. Onboarding issues go with LOWER churn |
| Region / city one-hot / home type | 4-Dec | -0.1..-0.3 pts (noise 0.23) |
| Gender | 4-Dec | Men 17.1% vs women 16.9% full exit by day 90 |
| Age (bureau, 70% coverage) | 4-Dec | PR-AUC +0.003..+0.004, but riskiest-2% precision LR -0.21 (3/12), GB +0.26 (7/12). Fails the precision rule. Offered as a switchable block for a live trial |
| Neural net (MLP 64-32) | 7-Dec | PR-AUC 0.183 vs GB 0.207; 0/12 folds |
| Stacking (LR+GB+GB->LR) | 7-Dec | top-2% +0.57, 10/12, but OOT 25.1 vs 25.3. Fails; ~10x train time |
| Pre-join MoEngage (pre-order browsing, order->delivery wait, KYC path) | 9-Dec, 11-Dec | No group passes (-0.4..+0.1). Pre-order block CV ROC 0.57-0.58 |
| Checkout tenure | 14-Dec | Not usable: every 2026 rental cart item = 1 month. Later tenure fields leak (see data traps) |
| Category churn-rate weighting (K1-K3) | 14-Dec | Fails on the 7-day target. On up-to-day-45 only 7-9/12 folds |
| 5 Dec-3 groups (help/exit, address, renewal/VAS/account/refunds, product mix, tickets) on the 7-day target | 14-Dec | None pass. Product mix passed only on the up-to-45 target and is now in use |
| SMS order-system events (SETTLEMENT_INITIATED, RENEWAL_OVERDUE, payment failed...) | 14-17 Dec | Gains only in the very top rows. Failed the strict test on the 90d label. Not in v1-90d |
| Outside-app intent for silent leavers (return tickets, penalties, settlement, relocation, city change) | 14-Dec | Covers 12 of 166 silent leavers (7%). No help |
| Full MoEngage event screen, nested (top 20/40 events re-selected in-fold) | 14-Dec | No gain. 80-100% of leavers with these events also hit return/dues pages first |
| Address / ACM / commitment pages, per-day global cut, 14-day no-repeat | 17-Dec | Not adopted (reach up, precision down, or ~same) |
| Cart-and-checkout block (cart_view, checkout, order_placed, checkout_no_order_days) | 18-Dec | Built in model + OOT, NOT in `CURRENT_BLOCKS`. p10 37.41 -> 37.68 (8/12), PR-AUC +0.001. Redundant (corr 0.89 with shopping events) |
| Retraining on other targets (14-day, up-to-day-45) | 14-Dec | Same reach on the business yardstick: a label change is a yardstick change, not a better model |

**Conclusion recorded 2-Dec:** return-flow information is saturated. Learning curve at 25/50/75/100% of data: PR-AUC
0.178/0.194/0.198/0.201 (flattening). Remaining levers are list size, target definition, and new non-app data for
silent leavers.

## Results by month (v1-90d, frozen, July-trained)

Riskiest 10%, policy C (`months_eval_10.csv`, data to 17-Dec). These are the canonical reference numbers: re-running
the scripts on the same data must reproduce them exactly.

| Month | Status | Precision | Recall | PR-AUC |
|---|---|---|---|---|
| July | out-of-fold (training month) | 37.3% | 49.4% | 0.323 |
| August | final | 37.3% | 49.0% | 0.331 |
| Sep 1-12 | final | 37.5% | 50.3% | 0.343 |
| Sep all | open (early read) | 32.4% | 50.0% | |
| October | early read | 12.2% | 43.3% | |
| November | early read | 4.4% | 25.2% | |

- The October/November numbers count only returns asked so far, so they say nothing about precision yet.
- Earlier runs quote July 1,469 caught / 49.6% / PR-AUC 0.321 (17-Dec), then 1,463 / 49.4% / 0.322 (21-Dec), and Sep
  0.341 in the call-list run. The 1,469 vs 1,463 gap is the random tie-break. Use the table above.
- The funnel and buckets below come from the 17-18 Dec run (1,469 caught). The canonical 21-Dec run has 1,463 because
  of the tie-break.
- **July cohort funnel at 10%:** joined 18,129 -> churned 2,960 -> caught 1,469 -> 30+ days before asking 720 (24.3%)
  -> 45+ days before 532 (18.0%).
- **Lead-time buckets at 10%:** 60+ days 289, 45-59 243, 30-44 188, 15-29 279, <15 470, not caught 1,351, asked
  before day 15 114, not scored 26. Median 29 days, mean 33.2, IQR 11-55.
- **By checkpoint:** 29.2% of churners caught by day 30, 43.5% by day 60. Per-customer PR-AUC 0.422, ROC-AUC 0.740.
  Pooled top-10% row precision 37.2% vs base 13.2%.
- **Policies at 10% (July):**
  - A: 8,664 calls, 55% repeats, 3,921 customers.
  - C: the same 1,463 caught (49.4%) with 3,922 calls (-55%). Volume is uneven: about 1,786 calls on day 15, then
    about 500-650 per checkpoint.
  - B: 8,664 customers called, 2,026 caught (68.4%) at 23.4% precision.
  - Equal volume, B@4.5% vs C@10%: same catch, but C catches earlier. 30+ days early: Jul 723 vs 594, Aug 667 vs 576,
    Sep 304 vs 263.
- **Weekly grid (days 7..84) alternative:** caught 55.5%, 30+ days early 27.9%, 4,489 customers flagged, precision
  36.6%. Not adopted.
- **OOT notebook:** Jul -> Aug PR-AUC 0.319 vs 0.323 in-time. Test Aug+Sep: 0.328 vs 0.322.
- **Grid by call share and lead time:** precision/recall/accuracy/caught for shares 1/2/5/10/20% x flagged 0/15/30/45/60+
  days before asking, per month and rule. The grid is `months_grid.csv` and the playground "Later months" tab.
  Accuracy is below "call no one" everywhere, so do not use accuracy as a headline.

### Who the model catches and misses (earlier eras: 15d v14 data 7-Dec; 45d false alarms 14-Dec)

- 57.9% of leavers opened return pages before scoring. Riskiest 10%/5%/2% catch 61.5/47.7/32.2%. Visitors in the last 7
  days are caught at 93.7/85.9/66.6%.
- Weak spots: days 14-28 (53% silent), baskets of 3+ items, movers. Catch is flat by platform, discount and city.
- False alarms at the riskiest 1% of rows (45d era, 14-Dec): 12.5% hit, 8.6% churn later by day 45, 29.7% on days
  46-90, 10.7% after 90, and 36% stay.

## Data traps and source-table gotchas

**Labels and returns**
- `return_items.fulfillment_date` is filled ~99.5% until Q3-2025, 25% in Q4-2025, 0% in 2026. `cancelled_at` was never
  filled before 2026. Use `state_transitions` with `entity_type = 'RETURN_ITEM'` (PENDING / COMPLETED / CANCELLED):
  a terminal row exists for >99.9%. A return request moves its item into a pickup state within 1 minute.
- `rental_churn_query` has one row per item per billing row: filter `rnk = 1` and collapse to one row per return.
  `churn_flag` is FULL if any item is FULL. The churn view also has a `user_id` column, so rename the cohort side
  before joining on items.
- **Request -> FULL pickup lag:** median 4 days, mean 5.6, p90 10, p99 22 (7-Dec, 9,140 leavers). This supersedes the
  20-Nov figure (p50 6 / p95 14 / p99 24) that `current_90d/HANDOVER.md` still quotes. With a 6-day buffer counted
  from the window end, the newest final week misses 7.5% of leavers, about 0.4% of all leaver labels.
- A FULL record does not always mean gone. In the 1yr+ cohort (3-Dec), 1,657 customers had a FULL record but still
  held items (they re-rented), and about 1,740 lost all items with no FULL record. Also pull items created after the anchor (swap/relocation replacements), or customers falsely look gone.
- Eligibility at S: exclude items covered by an open return request. Item exits are PICKED_UP / SWAPPED / PURCHASED /
  RELOCATED / CANCELLED, taken from the last exit-related transition before S. The return request date is the first
  RETURN_ITEM PENDING.
- 327 August customers had 2+ requests (252 with a cancelled one). Cutting at the FIRST request would lose
  placed-then-cancelled requests, so use the request behind the FULL pickup.

**Items, orders, tenure (leakage)**
- `items.payment_details*` and `snapshotted_delivery_address_id` are overwritten after the order. Take checkout facts
  from `orders` (`payment_details_discounts` viaOffers/viaCatalog/total; list value = `payable.byCashPreTax` +
  discounts.total; `orders.snapshotted_delivery_address_id`). `items.pricing_details` is stable. Migrated orders
  (`is_migrated_for_evolve`) have no payment details. Payment amounts cover the whole payment period.
- `items.tenure_in_months` / `tenure_in_days` / `tenure_start/end` are REWRITTEN at renewal and exit. They describe the
  current cycle, so using them leaks the outcome. Never use them as features. Renewals rows are created at renewal
  time (median day 58; they exist for 96% of stayers vs 20% of churners), so they leak too.
- Lock-in = `items.min_tenure_end_date`, about day 91 for 99.6% of new joiners. Requests on 1-month items spike in the
  2 weeks before it.
- `completed_tenures` = one row per monthly renewal cycle, written ~30 days before `tenure_end_date`. Do not use it;
  `renewals` carries the same events.
- **Sep-2026 bundle -> item renewal switch:** BUNDLE renewals stopped (84,106 in Aug, then 0), and items inside a
  bundle now renew one by one (~2.8 rows per bundle). Count once per bundle per `applicable_on`, with the bundle =
  COALESCE(bundle_id, original_bundle_id).
- Order/item cancellations: use `state_transitions` ORDER/ITEM -> CANCELLED as of S (490 of 2,733 upsells were
  cancelled, median same day).
- `services` table = agent-created visits only (2,632 rows ever). Use product concerns instead.
- RELOCATED item state exists only since Sep-2026. relocation_cart_checkouts start 31-Aug-2026; swaps Feb-2026.

**Product concerns** (table starts 2025-09-29)
- Every concern starts as a SURVEY_RESPONSE_AWAITED draft. 51% are auto-cancelled about 1 hour later; only
  UNDER_REVIEW counts as raised.
- `state` / `resolved_at` are current values and leak the future, so use transition times. "Open at S" = last state
  before S. Closed = ADDRESSED / REJECTED / CANCELLED; reopen is possible.
- `product_id = items.id` when `product_type = 'ITEM'`. User id = `try_variant_get(user_details_id, '$', 'bigint')`.

**MoEngage** (`furlenco_silver.moengage`)
- The data starts 27-Jun-2026. The older copy `furlenco_analytics.moengage.moengage_events` stops 19-Aug-2026.
- Events carry only `moengage_user_id`; join `moengage_users` for `user_id` (6% of customers have 2+ ids). A user_id
  can map to two different people/fur_ids, so prefer fur_id where possible. An internal test account went through
  the return flow ~95 times; exclude internal accounts from training.
- `event_timestamp` is UTC. `export_day` is the partition, NOT the event date: filter on the timestamp with 3 days of
  slack. Features must use export availability (`avail_n < S`). 99.4% of events are exported by the next day.
- `event_attributes` are EMPTY (`{}`). Only event, screen, medium, city_selected and session_start are usable. Event
  names are exact strings. System events (SMS Sent etc.) are calendar proxies.
- The MoEngage MCP connector has 2 rolling years of aggregated analytics, but per-user history is limited.

**Chatbot** (`furlenco_analytics.chatbot_data`, from 19-Aug-2026)
- Join on `auth_id` cast to bigint (= SMS user_id). `user_id` is the bot platform's own id. Filter
  `business_id = 16587`.
- story/skill/node columns are empty. Intent comes from menu-button clicks (`is_freeform = false`), the handover
  flag, `agent_metric` dispositions (from 2-Sep; human agents joined the chat 7-Sep) and feedback CSAT. Text is personal data: compute
  flags in Spark only.

**Other sources**
- NPS: `surveysparrow_answers.fur_id` is lowercase; uppercase it before joining panem `users.identifier`.
  `submission_time` is null 53% of the time; use `created_at` + 330 min. `furlenco_nps` exists for 2026 only.
- Kapture (`groot.kapture_tickets`): no user id (orderId always empty). Match by the last 10 phone digits or lowercased
  email inside SQL; PII must not leave Databricks. Use `createDate`, not the partitions. dispL1 'Outbound Calls' are
  Furlenco's own calls.
- Category: `items.catalog_item_id` -> `plutus_evolve.collection_products` -> `collections`, with
  `collection_type = 'PRODUCT_CONCERN'` (1 per product, 99.98%). CATEGORY_RENT is the storefront menu, not a filter.
  Roll brands up (Drink Prime/Livpure/Zunpure -> Water Purifier).
- Gringotts codes: mandate 0 new, 1 initiated, 2 active, 3 cancelled, 4 rejected, 5 paused. Payment 0 incomplete, 1
  failed, 2 completed, 3 expired. payment_type 2 = renewal.
- Gender/age exist only in KYC / credit-bureau tables. Approval is needed (purpose limitation) before use.
- `items.updated_at` is rewritten by a job. Do not use it as an event date.

**Method traps**
- "Silent" must be defined relative to the REQUEST day, not the last scoring day. The earlier 42% "silent" figure
  mixed in late visitors; see the analyses below.
- Compare scoring grids only with alert/catch tables. Compare versions with row metrics only on the same scoring days.
- A notebook export caught mid-run can look like a failed run. Wait for a stable export before judging.
- Feature selection on the same folds inflates gains. Re-select inside folds (honest selection, 24-Nov: 0.089 vs
  0.100).

## Analyses done and main findings

- **Early churn drivers v2 + findings doc (Oct-Nov).** Notebooks `early_churn_drivers_v2`, `Churn Analysis`,
  `return_reasons_x_drivers`, `churn_by_lockin_timing` (lock-in split dropped). 326,693 orders, 15.8% churned in 90
  days. 1-month plans 19.1% vs 4-6% for longer plans. Mattress-led +9.5 pp. MWEB +3.4 pp. Offer -2.5 pp. Late delivery
  does not raise churn. Old appliance models as a group do not churn more (OR 0.95), except a few low-spec models.
  Exit given an early return 69%. Docs: "Early Churn Drivers: Findings" https://claude.ai/artifact/T8UxieFHgcsxYJ8jq2am4o,
  short v2 doc https://claude.ai/artifact/RXaNLgKxwKQsJ3zuTV6kr2, methodology https://claude.ai/artifact/3Zsac9Aq3N5UXZrD3q5gM9.
- **Combined findings doc "Churn Drivers: Findings So Far"** (29-Oct): https://claude.ai/artifact/XFuLqymuHiYMHQCc2pXxkH.
  It covers 6 notebooks and has a 24-feature scorecard. **Artefact:** the MoEngage headline (96% vs 10%) is circular,
  because the window ended at pickup and contained the request. With a request-dated anchor: return screen 58.9% vs
  9.8% over 2 months.
- **Return-reason classifier** (`return_reason_classifier_v2`). Enrichments map to 13 groups; scope 2025+, completed,
  customer-placed FURLENCO_RENTAL returns. Layer 3 (embeddings) has never run on the real endpoint (0.7% of
  returns). Reasons by lock-in timing (±7 days of `min_tenure_end_date`, 2-Nov): around lock-in end need over 28.1%,
  price 15.3%, swap 11.2%, moved city 23.2%, full exit 65.5%. Before lock-in: need over 22.5%, quality 4.4%, full exit
  72.6%.
- **45-day churner buckets (2-Dec, Jul+Aug).** Days 14-45 leavers: moving city 33%, within city 11%, need over 16%,
  cost 13%, product 7%, no reason 20%. Days 0-13 = "bad start" (product/service problem 40% vs 16%). Bad onboarding is
  NOT more common in day 14-45 leavers. Mattress/bed-only joiners leave at 5.7% vs 2.2%.
- **July event screen** (`churn modeling/churn_15d/july_event_screen` + `july_event_screen.csv`, 310 events; source on
  branch `worktree-long-stayer-activities`, folder `churn_15d_notebooks/july_event_screen/`). Early churner signals
  2-4 weeks ahead: dispute flow 5.3 vs 0.5%, FAQ 9.1 vs 0.8%, TTO 5.6 vs 0.5%, bundle_break 3.9 vs 1.3%, ACM cancel
  autopay 10.1 vs 5.0%. Stayer signals: Order Placed, bulk tenure change, Renewal Tenure Selected, Autopay Pitch
  Accepted, CTD Merger. The offered "event attributes" step is moot because attributes are empty.
- **Full event screen (14-Dec, July).** 263 of 336 events fired; 65 Bonferroni-significant (23 in the model). No event
  lifts silent leavers >1.3x.
- **Long-stayer activities** (2024-25 joiners never returning, 1yr+). Notebook DELETED from Databricks 2-Dec; source on
  branch `worktree-long-stayer-activities`, `churn_15d_notebooks/long_stayer_activities/`. Long-stayers raise tickets
  half as often and pay fewer late fees; switching autopay OFF is a leaving sign. **Artefacts:** "pays ahead" (by
  construction) and "stayers are quiet in the app" (false on a fair window).
- **Active 1yr+ customers (3-Dec).** 70,006 holding items on 1-Jul, followed to 1-Dec: 21% left by returning, 16%
  unpaid 30+ days. Leave rate next month: return-flow bucket ~16% vs renew-and-pay ~2%. Docs (Google, ids): clear
  version `18fvvY40RTW_hEGf3TpoNCcVWRJXgQUxkiwel3CdOQyI` (current; older `1gh_Y34XQk-cFe0LXRFd_LamAqxScSyuNBnuoZoNV9lg`),
  every-event Sheet `1rcz2rBK58a82WErXGblfVyJikVwcyHh0GUUCc3Ho_0U`, never-returned doc
  `1s-YqGAyJfrK1-IUNA_hppt35WoP8CwFWJcHmW8o6_34`. Code on branch `worktree-long-stayer-activities`,
  `churn_15d_notebooks/one_year_activity/`.
- **July+August joiners activity (4-Dec).** Google Doc id `13VhjMzvJdrpJhGSdkuSiDwD_HYZG3qe1XXRmuWv9kiE`; code
  `ja_activity/` on branch `worktree-long-stayer-activities`. 34,263 joiners. Median request day 84; 41% on days 77-97
  (end of minimum rental). Stayers do more new orders, tenure changes and autopay acceptance. Churners show FAQ,
  buy-out, return pages and chatbot a month before. Chatbot-then-churned: 3,400 (chatbot users churn 17.6% vs 14.6%).
- **Silent churners (8-Dec, corrected).** Truly silent (no return-screen event before the request day) = 1,258 = 29.6%
  of 4,247 leavers; model catch 27.7% / 0.6% at top 10% / 2%. A further 532 (30% of the earlier "silent" 1,790) were
  late visitors who opened return screens after their last score. In the strict group the big lifts vanish; only
  autopay cancelled 1.5x, support ticket 1.4x and fewer renewal choices remain. 437 have no signal at all. Silent
  leavers place the request themselves in the app, same-day. 17-Dec July deep dive: no event is higher in silent
  leavers; only "less commitment" (Renewal Summary 24.1% vs 45.1%). Not usable.
- **Tech-help tickets (3-Dec).** `furlenco_analytics.default.tech_all`. Customers with a tech ticket leave in 30 days
  at 10.3% vs 5.3% expected (1.95x); billing 2.3x; 3+ day fixes ~2x. Only ~200 churners. Files:
  `analysis_tech_help/`.
- **Customer-month model table** design doc: https://claude.ai/artifact/5XTVFqg8XtXSqSjZawjD2n. It saved
  `furlenco_analytics.materialized_tables.model_table` (5% sample). MoEngage-only write-up:
  https://claude.ai/artifact/9yzn3GujYLUqrymFFXDGHa.

## Artefacts and where they live

**Databricks** (all under the original owner's user folder, `churn modeling/`; to be moved to shared)
- `churn_90d/`: `churn_90d_model` (run this; EARLY CATCH cell, COHORT FUNNEL, CHURNER_LEAD), `churn_90d_oot_test`,
  `churn_90d_checks`, `churn_90d_history`. The notebooks ran in Databricks 17-21 Dec (verified 23-Dec).
- `churn_45d/`: v15-v20 notebooks (superseded).
- `churn_15d/`: frozen v14.1 15-day model (`churn_15d_model`, `_checks`, `_history`), `july_event_screen` + CSV,
  `chatbot_then_churned_jul_aug.csv` (user ids + dates). `churn_15d_oot_test`: the first version was deleted on 2-Dec,
  then re-uploaded on v14 on 3-Dec (Sep-only like-for-like OOT test). Its source is in git.
- `Features finding/`: `00 Churn modeling tracker` and older analysis notebooks. Also `MoEngage churn presentation/`
  (holds the frozen 15d OOT snapshot).

**MLflow experiments** (under `churn modeling/`)

| Experiment | Id |
|---|---|
| `churn_90d/churn_90d_experiment` (holds run "FROZEN v1-90d (21 Dec 2026) - model for October test and trial", run id `d5fc7d1d3dd34414979aa338e3c0f51e`) | not recorded |
| `churn_90d/churn_90d_oot_experiment` | not recorded |
| `churn_90d/churn_90d_month_test_experiment` (6 runs, 14 numbered metrics + months_eval_10.csv + months_grid.csv) | 3950371637141728 |
| `churn_45d/churn_45d_experiment`, `churn_45d_oot_experiment` | not recorded |
| `churn_15d/churn_15d_experiment` | 2505022124235700 |
| `churn_15d/churn_15d_oot_experiment` | not recorded |

**Frozen model:** `current_90d/frozen/` holds `gb_july_v1-90d.joblib`, `MANIFEST.json` (61 features in order, sha256s,
reference results, pre-registered October test) and `freeze.py`. The original laptop copy is in
`churn_90d_workspace/frozen/`. Verified 23-Dec: retraining (`build_months90`) gives exactly the frozen scores.

**Git** (this repo, branch `worktree-churn-progress-deck`, folder `churn_15d_notebooks/`)
- `current_90d/`: live 90d notebooks, `HANDOVER.md`, `frozen/`, `call_list_and_month_test/`, `helpers/` (token from
  env `DATABRICKS_TOKEN`), `rollout/`, `playground/` (`index_live_v15.html` = latest), `handover/`, `sql_ja5/`.
- `current/` (15d), `current_45d/`, `current_46`..`current_51` (v16-v20), `plan_v20_tests/`, `tested_not_added/`,
  `model_45d/`, `backup_v14_1_before_v15/`, `retired_2026-11-25/`, `analysis_tech_help/`, plus `build*.py` /
  `harness*.py`.
- Branch `worktree-long-stayer-activities`: `ja_activity/`, `july_event_screen/`, `long_stayer_activities/`,
  `one_year_activity/`.
- The GitHub remote is on a personal account and must be transferred to the company org.

**Local data** (original laptop, not in git): `churn_90d_workspace/` (842 MB per the 22-Dec handover; 834 MB on 21-Dec;
customer-level). It holds `ja5/`
(Jul-Nov pulls to 17-Dec), the `ja2`/`ja3` subsets, `dyn_v90all.pkl`, harness/build scripts and `imp/` (analysis
scripts, playground sources). Run scripts from that folder. It must move to company storage (e.g. a Databricks
Volume). A re-pull will not match the 17-Dec copy exactly.

**Pages and docs**
- Churn Model Playground: https://claude.ai/artifact/NwDevyiHkrLNvZbrAzSHES (90d; tabs Explore, Later months, Present
  to the team). It is shared org-wide, and its July dataset carries user_ids.
- Churn model rollout plan: https://claude.ai/artifact/L6vTvruovLqYtPogPxazhp (private to the original owner).
- 15-Day Churn Model Progress deck (15d era): https://claude.ai/artifact/AwoV2m3SobRdGvCWHKXKTs.
- Tech tickets to churn page (offered for deletion): https://claude.ai/artifact/JTa8AJA7cyag7YaUnBGars.
- July 45-day leaver Google Docs (ids): day-1 scoring `1Yw-gQj0KVNFrWyJFhUHPSjQ43ODtvMagt1agUPRp0q0`; day-3
  `1FoKVNSVUfJzbu4UegHmS7nImsIzycDcmmXwEzvuzRcw` (superseded); day-3 July-only
  `18s3OlPMFxfQG5Ac0Rt3SZX8piDpuOnPAG58Jj-IPQJw`.
- Handover and tracker Google Docs: see "Start here". Google Doc ownership still has to be transferred.

## Notebook conventions

- Spark only for reads: `spark.table(T).filter(...).select(...).toPandas()` inside one `read()` helper. All logic goes
  in pandas/numpy. No `%sql`, `spark.sql("...")` or `F.expr` strings. `F.try_variant_get` works for VARIANT casts.
- Serverless: no `.cache()`/`.persist()`. An OOM kills the process and wipes every variable. Set
  `spark.sql.session.timeZone` to UTC before `toPandas()`. Wrap DATE columns in `pd.to_datetime`. The runtime is
  pandas 3 / statsmodels 0.15 (RE2 regexes).
- One model = 3 notebooks: **model** (SETTINGS cell is the only cell to edit: VERSION, CHANGE, ACQ dates,
  `CURRENT_BLOCKS`, `REFERENCE_*`, `LABEL_BUFFER_DAYS`, `LOG_RUN`), **checks** (`%run` the model with
  `LOG_RUN = False`) and **history** (MLflow scores table, change log, feature dictionary).
- New feature block = one cell registering `OPTIONAL_BLOCKS[name] = {features, build}` + its name in
  `ALL_BLOCK_NAMES`. Switch blocks only via `CURRENT_BLOCKS`. Every block is always built.
- 13 sanity checks (PASS/WARN/FAIL) gate MLflow logging (`SANITY_OK`). The MLflow log keeps headline metrics only;
  details go in attachments (`all_scores.csv`, `per_scoring_day.csv`, `sanity_checks.csv`).
- Every change gets a change-log row and feature-dictionary rows in the history notebook. Markdown describes only the
  features in use.
- Local testing: harness scripts swap Spark reads for CSV pulls and must reproduce live numbers.

## Open questions / not yet done (as of 23-Dec-2026)

- Build the live scoring notebook/job (weekly checkpoints, policy C, frozen model, `prep` applied).
- October holdout read (~mid-Feb 2027) with the frozen joblib. Only then consider retraining (v2) on more months.
- Run the January-joiner randomised trial; check 1 mid-Feb, check 2 early May.
- Silent leavers (~30% of churners) have no usable app or non-app signal yet. Untested: address/pincode, lease and
  relocation intent tagged at the source, and care-call reasons (27% had a ticket, 13% an outbound care call before
  asking, without intent tagging).
- Age as a switchable block for a live trial (offered, not done). It is bureau/KYC data: on 4-Dec it was flagged as
  needing a legal/compliance OK (purpose limitation), and use was then approved for the test.
- Chatbot features re-test now that more months have chatbot data.
- Product mix / category weights on an "up to day 45" target performed better. Target choice is a business
  yardstick question.
- Return-reason classifier layer 3 never run on the real endpoint.
- Monitoring: score drift and per-month precision via `months_eval.py` / `months_grid.py`. After the folder moves,
  set `MONTH_TEST_EXPERIMENT`.
- Transfer items still open at handover: move the Databricks folder to shared, transfer the GitHub repo to the company
  org, upload the 842 MB data to company storage, transfer Google Doc ownership, share the artifacts, revoke personal
  tokens. Review the user_ids in the shared playground dataset.
