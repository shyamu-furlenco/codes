# Anomaly Scan — verification pass over the churn insights

**Run:** 2026-07-14, after the main report and the why-6-months follow-up were finalized.
**Scope:** adversarial re-check of every load-bearing data point in `REPORT.md`, plus a hunt for data-quality anomalies in `furlenco_gold.analytics.rental_churn_query` (window Jul-24 → Jun-26, deduped `rnk=1`, 744,415 items).
**Queries:** `sql/11_anomaly_scan.sql` · **Charts:** `charts/make_anomaly_charts.py` (the `a_*.png` files). Corrections found here have been applied to `REPORT.md` (§3, §8, §9) — this file is the audit trail.

---

## Corrections to previously-stated insights (found and fixed)

### C1. "More items go late, they don't go later" — WRONG on the second half 🔴 corrected
The Mar-26 late-pickup break was described as a count increase with flat duration (avg ~4–5 late days). Decomposing lateness duration by month shows the *tail thickened dramatically*:

| returns, late by | Oct-25 | Feb-26 | Mar-26 | May-26 | Jun-26 |
|---|---|---|---|---|---|
| 1–2 days | 3,185 | 3,781 | 3,888 | 4,303 | 3,984 |
| 3–4 days | 2,314 | 2,518 | 3,620 | 3,655 | 3,315 |
| 5–7 days | 1,398 | 2,049 | 3,157 | 3,767 | 4,200 |
| 8–14 days | 749 | 973 | 1,806 | 2,953 | 2,901 |
| 15–30 days | 77 | 75 | **200** | **827** | 351 |
| >30 days | 7 | 27 | 62 | 45 | 44 |

The 1–2-day bucket (billing-boundary noise) is flat; the 5–14-day buckets tripled-to-quadrupled and 15–30-day grew up to ~11x. The average stayed ~5 days only because the huge 1–2d bucket masks the tail. **The break is genuine physical pickup-delay growth — a queue/SLA slippage signature — which strengthens, not weakens, the ops finding.** It also confirms the break is not a billing-definition artifact.

![C1 — late-duration mix shift](charts/a_c1_late_duration_shift.png)

### C2. "84% of pickups within ±30d of contract end" — partly tautological for the MTM majority 🔴 corrected
For 1-month (month-to-month) items — 72% of churned returns — `items.tenure_start_date → tenure_end_date` is the *rolling 30-day cycle* (median span exactly 30d; 95.2% ≤35d), not an original contract window. Any pickup inside the final cycle is automatically "within ±30d of contract end," so the 84% figure carries little information for MTM items. The ±7d figure (51% vs a ~25% uniform-within-cycle baseline) still shows ~2x boundary clustering, and the stat remains fully meaningful for 3/6/12-month contracts (their spans measure 90/181/364 days as expected). **The primary evidence for renewal-gate churn is the activation-anchored weekly comb (chart 05), which has no such circularity.** Report §8 rephrased.

![C2 — contract window vs actual tenure](charts/a_c2_contract_span_vs_tenure.png)

*For the 1-month majority the blue bar (contract window) is just the current 30-day cycle — pickup being "near" its end is close to guaranteed. For 3/6/12-month contracts the window is a real term, and there the proximity stat is meaningful.*

### C3. 3-month contracts spiking at months 4 and 9 "due to pickup lag" — explanation refuted 🟠 corrected
Return-created → pickup lag is median **5 days**, p90 11 days, zero negative rows — far too short to push month-3 term exits to month 4. The month-4/9/15 spikes are more consistent with *term-plus-one-monthly-renewal* (91d + 30d ≈ 121d = m4) and multi-term chaining, but this is unproven — left as an open question in the report. (The related oddity stands: 3-month contracts out-survive 6-month ones, median 285d vs 186d.)

### C4. Acquisition-vs-churn growth compared mismatched half-year types (H2-24 vs H1-26) — corrected 2026-07-15 🔴 corrected
The headline finding and §9 compared **H2-24 (Jul–Dec 2024) against H1-26 (Jan–Jun 2026)** to produce "+58% acquisitions vs +90% full churns." These are different half-year *types* 18 months apart: H1 halves (Jan–Jun) fully contain the Mar–Jul moving-season peak (§2), while H2 halves (Jul–Dec) only catch its tail and include the Oct–Nov slump — so the comparison conflates genuine YoY drift with a seasonal-composition mismatch, understating or overstating growth depending on the metric.

Re-queried `furlenco_gold.analytics.delivered_revenue_base_query` and `rental_churn_query` directly on two uniform, non-overlapping 12-month periods (Jul-24→Jun-25 vs Jul-25→Jun-26), using the same documented patterns as sql/13–14 but with a direct annual `COUNT(DISTINCT ...)` rather than a sum of monthly values (the latter double-counts a customer who has two acquisition or two FULL-churn events within the same 12-month period — the same effect already disclosed in §9's side notes for the full 24-month window, 305,066 events vs 280,502 distinct customers).

| | Year 1 (Jul-24→Jun-25) | Year 2 (Jul-25→Jun-26) | YoY |
|---|---|---|---|
| New customers (distinct) | 127,799 | 166,677 | +30.4% |
| FULL-churn customers (distinct) | 79,212 | 117,870 | +48.8% |
| Net customer adds | +48,587 | +48,807 | +0.5% |
| FULL churns per 100 acquisitions | 62.0 | 70.7 | +8.7pp |
| Items delivered | 476,086 | 627,219 | +31.7% |
| Items churned | 287,548 | 456,866 | +58.9% |
| Net item adds | +188,538 | +170,353 | −9.6% |

**Direction of the finding is unchanged — churn is still growing meaningfully faster than acquisition — but the magnitude and the most important nuance were wrong.** The original framing (+58% vs +90%, "margin thinning") implied acquisition was still growing solidly, just not quite keeping pace. The corrected picture is sharper: net customer adds are essentially **flat** year over year (+48,587 → +48,807, +0.5%), achieved only because acquisition volume grew 30% to offset churn growing 49% — the business is working much harder to tread water, not merely growing at a thinning margin. Items delivered/churned tell the same corrected story (+31.7%/+58.9%, not the original +55%/+112%); net item adds fell 9.6%, not 21%.

Applied to `REPORT.md`: headline finding #1, §9 (new Year-1/Year-2 table added, half-year table kept but relabeled same-half-type-only, replacement-load and net-customer-trend bullets updated), and charts `06_acquisition_vs_churn.png` / `07_items_in_vs_out.png` regenerated via `charts/make_chart_06.py` with corrected titles and a 12-month (not 6-month) net-item-adds average line.

---

## Data anomalies found (ranked)

### A1. `post_ctd_pickup_days` disagrees with `charged_till_date_from_item` on 17.7% of rows 🟠 definitional, material
132,035 deduped rows (125,887 returns = 17.5%; 6,148 TTO = 23.4%) have `post_ctd_pickup_days ≠ pickup_date − charged_till_date_from_item`. When they disagree, the pipeline's implied paid-cycle end sits ~1 billing cycle *later* than the SMS watermark (median gap −31d, p05 −244d). Consequence: **96,581 returns (13.4%) flip between "on-time" and "late" depending on which definition you use** — the report's late-pickup *levels* are definition-dependent (they use the pipeline's RR-cycle-based `post_ctd_pickup_days`). The Mar-26 *break* is robust regardless (C1 shows real duration growth, and the definition didn't change across months). Likely cause: Furbooks RR cycle end vs SMS `charged_till_date` lag/invoicing timing — worth confirming with the pipeline owner before quoting absolute late-shares externally.

![A1 — definition-dependent late verdicts](charts/a_a1_definition_flips.png)

### A2. A quarter of churned items forfeit ≥19 paid days; 4,036 items were picked up >180 days before their paid-through date 🟡
Distribution of `post_ctd_pickup_days`: median **−5** (the typical churned item leaves 5 paid days unused), p25 −19, p01 −149, min **−646**. The deep-negative tail (4,036 items ≤−180d, 0.54%; two below −365d) means items picked up while charged-till extends 6+ months beyond — prepaid exits or stale `charged_till` values. Business implication: for ~25% of churns the revenue stops *after* the physical exit, so churn-month revenue attribution via `revenue_loss_month` (which the report uses) is the right choice — pickup-month attribution would overstate immediate loss.

![A2 — paid days left at pickup](charts/a_a2_paid_days_left.png)

### A3. 6,306 "instant churns" (≤14 days from activation), including on committed contracts 🟡
4,832 on month-to-month, 1,147 on 6-month and 324 on 12-month contracts, median tenure 6–9 days, all `return_item_state = 'COMPLETED'`. These look like early cancellations / service returns (DOA, wrong item, instant regret) that are indistinguishable from behavioral churn in this table (0.9% of returns). Any "0–30d churn" metric quietly includes them.

### A4. Residual rnk=1 duplicates are benign — dedup choice is immaterial ✅ quantified
2,250 duplicated `item_ids` (4,829 rows): **zero** conflicts on `pickup_date`, `churn_flag`, or `Transaction_type`; 983 differ on revenue with a total spread of ₹75,197 (max ₹1,018/item) — 0.02% of the ₹38.6 Cr total. Any tiebreaker yields the same insights.

### A5. The >5-year tenure tail is entirely the migrated legacy book ✅ explained
3,296 churned items exceed 5 years of tenure; **100% have `is_migrated_for_evolve = 'true'`** (vs 4.4% migrated overall); none exceed 10 years. The 1,000-day medians on legacy item names in §5 are real old-book behavior, not date corruption.

## Checks that came back clean ✅
- **Revenue additivity is exact:** `total_taxable_amount_value` = item + attachment + both VAS components on all 744,415 rows (0 violations > ₹1).
- **Event ordering:** zero returns picked up before the return event was created.
- **Cross-foots:** every monthly/bucket decomposition in this scan re-sums to its parent total (e.g., Mar-26 late buckets sum to the 12,733 late items reported earlier).
- Previously verified and still standing: 0 negative tenures, 0 `base_price` cast failures, 9 null activations, 100% join coverage to SMS `items`.

## Net effect on the report's conclusions
- **Unchanged:** the renewal-gate comb, the 3/6/12-month wall decomposition, contract-mix numbers, FULL≈PARTIAL timing, item/price/Care-Plan findings, TTO economics, all revenue totals.
- **Strengthened:** the Mar-26 ops break (real duration growth, not definitional).
- **Weakened/reworded:** the contract-end-proximity statistic (C2) and the 3-month-contract lag explanation (C3).
- **New caution:** quote late-pickup *levels* only together with their definition (A1).
