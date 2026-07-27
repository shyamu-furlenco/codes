# Rental Churn & Acquisition — Deep Dive on `furlenco_gold.analytics.rental_churn_query` × `delivered_revenue_base_query`

**Analysis window:** 2024-07-01 → 2026-06-30 (24 complete months; same window for both tables — churn by pickup month, acquisition by activation month) · **Run:** 2026-07-14
**Churn table** (`rental_churn_query`): 5,972,375 rows · pickups 2023-09-04 → 2026-07-14 · `refreshed_at` 2026-07-14 12:44 (IST per column doc). Sections 1–8 were run against the same-day 08:44 refresh; all 24 monthly window totals re-verified identical after the 12:44 refresh.
**Acquisition table** (`delivered_revenue_base_query`): 2,364,039 rows · activations 2013-05-30 → 2026-07-14 · `refreshed_at` 2026-07-14 12:44 — same refresh batch as the churn table (<1 s apart), so §9's cross-table comparison has no freshness skew.
**Churn basis:** 746,994 `rnk = 1` rows in window → **744,415 unique churned items** after dedup (2,579 residual duplicate rows, 0.35%, removed by keeping the latest billing cycle per `item_ids`)
**Churn population:** 718,138 returns (96.5%) · 26,277 TTO buyouts (3.5%) · FULL 511,608 (68.7%) · PARTIAL 232,807 (31.3%)
**Acquisition basis (window):** 305,066 new-customer acquisition events (280,502 distinct customers) · 401,009 delivered orders · 1,103,305 items delivered · ₹51.2 Cr first-cycle delivered revenue
**Total monthly recurring revenue attached to churned items:** ₹3,864 lakh (each item's monthly value counted once; avg ₹519/item)

Every number reproduces from the queries in `sql/` (file referenced per section). Read-only analysis. Sections 1–7 use only the churn table; section 8 (why-6-months follow-up) joins SMS `items` on the unambiguous key `item_ids = items.id`; section 9 aggregates the acquisition table alongside the churn spine at month grain — deliberately no row-level join (different grains, different event types).

---

## Headline findings

1. **Churn is outpacing acquisition — growth still nets positive every month, but the margin is thinning.** Comparing the two uniform, non-overlapping 12-month periods in this window (Year 1: Jul-24→Jun-25 vs Year 2: Jul-25→Jun-26 — corrected 2026-07-15, see `ANOMALIES.md` C4): new customers +30.4% vs customers fully churned +48.8%; items delivered +31.7% vs items churned +58.9%. Net customer adds stayed positive both years but were essentially flat (+48,587 → +48,807, +0.5%) even as the business needed 30% more acquisition volume to get there; the replacement load rose from 62.0 to 70.7 full-churn exits per 100 new customers, growth efficiency fell from 38.0 to 29.3 net adds per 100 acquisitions, and net *item* adds shrank ~10% — the growth engine is working substantially harder for essentially the same net customer gain as a year ago. (§9)
2. **The modal churn happens right after the 6-month mark, and FULL churns are no slower than PARTIAL.** Median time from activation to pickup is 184 days; FULL (185d) and PARTIAL (183d) are statistically indistinguishable on timing. Losing the whole customer takes no longer than losing one item — there is no "gradual wind-down" signature in the timing.
3. **Returns and TTO buyouts are different species.** Returns exit at median 183 days; buyouts at median 314 days, with 38% past one year. Early exits (≤90 days) are 18.8% of returns but only 7.4% of buyouts.
4. **A late-pickup step change in Mar-2026.** The share of returned items picked up *after* the paid period ended was range-bound at 22–30% for 20 months, then jumped to ~33.5% in Mar-2026 and has held there through Jun-2026. Both the count **and the duration** of lateness grew: 5–14-day-late items roughly tripled and 15–30-day-late grew up to ~11x vs late-2025, a pickup-backlog signature (the average stays ~5 days only because 1–2-day lates still dominate — see `ANOMALIES.md` C1). Independently corroborates the collections-process finding in `../2026-07-13_phase1_deep_dive/INSIGHTS.md` #3.
5. **Time-to-churn is lengthening, not shortening.** Median tenure at churn for FULL returns was stable at 177–187 days for 21 months, then rose to 211/215/207 days in Apr/May/Jun-2026 — consistent with the large mid-2025 delivery cohorts aging into churn. Meanwhile monthly churn volume roughly doubled (18.8k → 45.6k items) and MRR lost grew ₹106L → ₹233L/month.

---

## 1. Time to churn (activation → pickup)

![Time-to-churn distribution](charts/01_time_to_churn_distribution.png)

| | Returns | TTO buyouts | All |
|---|---|---|---|
| items (with activation date) | 718,129 | 26,277 | 744,406 |
| mean | 262d | 428d | 268d |
| p25 / **median** / p75 | 100 / **183** / 324 | 177 / **314** / 519 | 102 / **184** / 331 |
| p90 | 510d | 935d | 527d |
| share ≤90d | 18.8% | 7.4% | 18.4% |
| share >365d | 19.1% | 38.2% | 19.8% |

- 62% of return churn lands in the 91–365-day band — the dominant exit path is "one rental term and out."
- The distribution has a long right tail (mean exceeds median by ~45%): a fifth of items survive past a year before churning.
- By `churn_flag`, the bucket shapes are near-identical (FULL median 185d, PARTIAL 183d) — segmenting timing by FULL/PARTIAL adds nothing; the segments differ in *scale*, not *when*.

*SQL: `sql/01_tenure_stats.sql`, `sql/02_tenure_buckets.sql`*

## 2. Trend and seasonality

![Monthly trend](charts/02_monthly_trend.png)

- **Volume:** 18,784 items churned in Jul-24 → 45,551 in Jun-26 (+142%). Both flags grew in lockstep; the FULL:PARTIAL mix held near 69:31 all 24 months. TTO buyouts grew slower (+70%, 911 → 1,546/month), so the return share of churn is creeping up.
- **Seasonality:** local peaks each Mar–Jul (moving/relocation season): Mar-25 (+20% MoM), May-26 is the 24-month high (47,484 items).
- **Time-to-churn drift:** FULL-return median tenure was 177–187d for 21 straight months, then 211 / 215 / 207d in Apr/May/Jun-26. PARTIAL returns moved less (184 → ~190d). TTO medians are noisier (monthly n ≈ 1–1.5k) with no clear drift.
- Churn is not accelerating per-item — the recent cohort churns *later* — but the sheer base growth means absolute churn and revenue loss keep climbing.

*SQL: `sql/03_monthly_trend.sql`*

## 3. Revenue impact and loss timing

- MRR attached to churned items: ₹106.5L (Jul-24) → ₹233.5L/month (Jun-26). Average value per churned item is flat (₹505–₹575) — revenue loss growth is volume-driven, not mix-driven.
- **Late vs on-time attribution:** items picked up after the paid period (`post_ctd_pickup_days > 0`) carry 26–27% of items and a matching ~26% of lost MRR in stable months; since Mar-26 that rises to ~31–34% of the monthly loss (₹64–78L of ₹197–239L).
- Most late items are 1–7 days late (median 4), so per-item leakage is modest — but since Mar-26 the duration tail has thickened sharply (8–14d late ~3x, 15–30d up to ~11x vs late-2025), so both count and duration are deteriorating (`ANOMALIES.md` C1). Note the late/on-time *level* depends on the pipeline's paid-cycle-end definition, which disagrees with SMS `charged_till_date_from_item` on 17.7% of rows (`ANOMALIES.md` A1); the trend is robust to this.
- Bucketing by `revenue_loss_month` instead of pickup month shifts amounts by roughly one month but tells the same story. Note the edge months of `revenue_loss_month` (Mar–Jun-24 and Jul–Aug-26) are incomplete by construction, because the cohort is bounded by *pickup* date — don't read trend off those endpoints.

![Late pickup share](charts/04_late_pickup_share.png)

- The Mar-26 step (26.0% Feb → 33.6% Mar, holding 32–34% since) is specific to returns; TTO "late" share is ~4% throughout (expected — a TTO's churn date is the buyout order date, not a physical pickup).
- Late-pickup *revenue* on returns doubled from the 2025-H2 run-rate: ₹38–43L → ₹65–78L/month in Mar–Jun-26.

*SQL: `sql/06_late_pickup_by_churn_month.sql`, `sql/07_revenue_loss_by_month.sql`*

## 4. FULL vs PARTIAL churn

![FULL vs PARTIAL](charts/03_full_vs_partial.png)

| metric | FULL | PARTIAL |
|---|---|---|
| items | 511,608 (68.7%) | 232,807 (31.3%) |
| distinct customers | 189,084 | 67,995 |
| items per customer-churn | 2.7 | 3.4 |
| median tenure | 185d | 183d |
| avg MRR per item | ₹523 | ₹510 |
| total MRR lost | ₹2,677L | ₹1,187L |
| late-pickup share | 25.5% | 29.2% |
| TTO share of items | 2.6% | 5.6% |

- **Timing is identical; the difference is scale and mode.** FULL churn takes 2.7 items and the whole customer at once.
- PARTIAL churners are somewhat more prone to late pickups (29.2% vs 25.5%) and twice as likely to churn an item via buyout (5.6% vs 2.6%) — consistent with continuing customers curating their setup, while full exits skew to plain returns.
- TTO buyouts split almost 50:50 between FULL (13,279) and PARTIAL (12,998) — meaning half of all buyouts are a customer's *final* interaction, not an add-on purchase by a continuing subscriber.
- Caveat: a customer appears in both columns if they partial-churned earlier and fully churned later in the window, so the user columns don't sum to unique customers.

*SQL: `sql/04_full_vs_partial.sql`*

## 5. Item-level patterns

Minimum-volume cutoff: **≥1,000 churned items in the window** → 125 item names qualify, covering 623,520 items (83.8%). The excluded long tail (1,271 names, 120,895 items, 16.2%, ₹882L) is dominated by legacy catalog names with very long tenures (average of medians 774d) — old-catalog items still returning at slow rates, not a fast-churn problem.

**Largest revenue losses** (concentration: top 5 names = 24% of all lost MRR):

| item | items | median tenure | ≤90d share | MRR lost |
|---|---|---|---|---|
| Refrigerator Single Door 190L | 52,227 | 185d | 16.2% | ₹334L |
| Washing Machine Top-Load 6KG | 41,572 | 195d | 14.9% | ₹303L |
| Mattress Premium Foam Queen | 29,039 | 185d | 19.0% | ₹135L |
| Blanca Queen Bed (Teak) | 21,071 | 179d | 19.1% | ₹95L |
| Cruxe Mid-Back Office Chair | 29,030 | 188d | 14.7% | ₹74L |

**Disproportionately fast churners** (≥1,000 items; portfolio baseline ≤90d share is 18.4%):

| item | items | median tenure | ≤90d share |
|---|---|---|---|
| Premium Foam Mattress Single | 5,482 | 95d | 43.2% |
| Premium Foam Mattress King | 3,274 | 97d | 42.2% |
| Cruxe Premium Office Chair w/ Headrest | 1,857 | 113d | 35.8% |
| Haimish King Bed (Lyon Walnut) | 1,503 | 120d | 33.5% |
| Premium Queen Foam Mattress (4") | 8,436 | 121d | 32.0% |
| Blanca Single Bed | 7,949 | 125d | 30.6% |

The fast-churn cluster is **mattresses and single/king beds** — short-horizon bedroom needs (guests, temporary stays). These rent with a known short intent; tenure-based pricing or minimum-tenure terms would monetize that intent better than standard monthly pricing.

**Price bands** (`TRY_CAST(base_price)`, returns): cheaper items churn faster — <₹500/month: median 180d, 19.6% within 90d (53% of return volume); ₹1,000–1,999: median 243d, 15.6%; ₹2,000–4,999: 224d. The ₹5,000+ band has only 31 return items (ignore). All rows cast cleanly — no unknown band appeared. Premium items are stickier by ~2 months; budget items dominate both volume and total loss (₹1,083L below ₹500).

*SQL: `sql/05_item_and_price_bands.sql`*

## 6. Care Plan (VAS) correlation

| segment | items | median tenure | ≤90d share | avg MRR |
|---|---|---|---|---|
| Returns · with Care Plan | 486,321 (67.7%) | 181d | 19.8% | ₹531 |
| Returns · no Care Plan | 231,817 | 188d | 16.6% | ₹489 |
| TTO · with Care Plan | 16,429 (62.5%) | 286d | 8.0% | ₹564 |
| TTO · no Care Plan | 9,848 | 357d | 6.5% | ₹551 |

**Care Plan items churn slightly *faster*, not slower** — a week earlier at the median for returns, and 3.2pp more likely to exit within 90 days. The gap is wider for buyouts (286d vs 357d). Care Plan attach does not look protective against churn in this data. Strong caveat: this is correlation only — Care Plan attach rates vary by product, price point, and order era, all of which independently drive tenure; a cohort-controlled analysis would be needed before concluding anything causal. FULL-churn share is essentially flag-independent (69.7% vs 68.7%).

*SQL: `sql/09_care_plan.sql`*

## 7. Exploratory: TTO buyout economics

| tenure at buyout | buyouts | median price | price ÷ monthly rent | coupon used | FULL share |
|---|---|---|---|---|---|
| 0–180d | 7,412 (28%) | ₹4,665 | 10.0× | 90.3% | 43.7% |
| 181–365d | 8,819 (34%) | ₹4,531 | 9.5× | 91.6% | 51.3% |
| 366–730d | 6,145 (23%) | ₹4,171 | 8.6× | 90.6% | 54.9% |
| 730d+ | 3,901 (15%) | ₹3,410 | 6.7× | 84.0% | 55.0% |

- **62% of buyouts happen within the first year**, and the earliest buyers pay the most — a median 10 months' rent within the first 6 months. Early TTO is effectively a high-margin exit ramp, but every early buyout also truncates a rental stream *and* removes the asset from re-rent inventory; whether 10× clears that bar depends on asset cost and re-rent economics, which sit outside this table.
- ~90% of buyouts carry a discount coupon — list TTO pricing is essentially never paid; the coupon ladder is the real price.
- `TTO_amount` is populated on 100% of buyout rows (0 nulls), and nulls on return rows are expected by design.

*SQL: `sql/08_tto_economics.sql`*

---

## 8. Why churn clusters at ~6 months (follow-up deep dive)

This section joins the churn spine to SMS `items` (`item_ids = items.id`, 100% join coverage) to explain the tenure distribution's shape. Run 2026-07-14.

![Tenure comb](charts/05_tenure_comb.png)

**The "6-month modal churn" is not one behavior — the smooth distribution was an artifact of coarse buckets.** At weekly resolution the distribution is a comb of spikes at every monthly renewal boundary — the comb is activation-anchored and assumption-free, and it is the primary evidence that churn is a billing-gate decision. (A secondary check — pickup vs `items.tenure_end_date` — shows 51% of returns within ±7 days of cycle end vs a ~25% uniform baseline; but for month-to-month items that statistic is weak by construction, since their `tenure_start→end` window *is* the rolling 30-day cycle — see `ANOMALIES.md` C2.) Customers don't drift away — they decide at renewal time.

Three populations own the three big walls:

| spike (±1 week) | items | composition | interpretation |
|---|---|---|---|
| **Month 3** — the true single mode | 75,649 | **97% on 1-month (month-to-month) contracts** | Life-stage/short-intent demand ending naturally; matches the fast-churn mattress/single-bed cluster. Highest autopay (29%) and Care-Plan (71%) attach — these are engaged, *deliberate* short renters, not payment failures. |
| **Month 6** | 53,988 | **57% are 6-month-contract expiries** + 40% month-to-month | Minimum-tenure commitment served, exit at the first penalty-free gate. 6-month contracts put 41% of ALL their churn at exactly month 6 (41,971 of 102,650). |
| **Month 12** | 23,626 | 37% 12-month contracts + 32% MTM + 22% 6-mo (2nd term) | Anniversary wall; TTO buyouts also peak here (weeks 51–52). 12-month contracts put 30% of their churn at exactly month 12. |

**Contract mix of churned returns:** 1-month 516,422 (71.9%, median tenure 152d) · 6-month 102,650 (14.3%, median 186d) · 3-month 56,953 (7.9%, median 285d) · 12-month 41,216 (5.7%, median 368d). The overall median of 184d is just where these overlapping curves' mass balances — it is not itself a decision point.

Notable secondary findings:
- **Commitment mostly works, with one anomaly.** Longer commitments retain longer (1-mo → 152d, 6-mo → 186d, 12-mo → 368d median), but 3-month contracts (median 285d) outlast 6-month ones — 3-month committers renew repeatedly (exit spikes at months 4, 9 and 15; 19% survive past 18 months). Worth a dedicated look before pushing everyone to longer terms.
- **~22% of 6-month-contract churns exit before serving the term** (months 0–5, 22,179 items) despite the minimum-tenure penalty.
- 3-month contracts' exit spikes land at months 4, 9 and 15 rather than at clean term multiples. Pickup lag does **not** explain this (return-created → pickup is median 5 days, p90 11 — `ANOMALIES.md` C3); the pattern better fits "3-month term + one monthly renewal" (≈121d ⇒ month 4) and multi-term chaining, but remains unresolved.

**Retention implication:** the intervention calendar should be anchored to each item's *renewal gates*, not a fixed day-150 trigger — for the month-to-month majority the battle is largely decided by gate 3, and for committed contracts the save window is the 30–45 days before `tenure_end_date`, which is a precisely known date per item.

*SQL: `sql/10_why_six_months.sql` (queries A–E) · Chart: `charts/make_chart_05.py`*

---

## 9. Acquisition vs churn — the growth picture

Acquisition metrics come from `furlenco_gold.analytics.delivered_revenue_base_query` using its documented canonical patterns: new customers = `COUNT(DISTINCT fur_id)` where `activation_date = acquisition_date` (never `acquisition_type = 'New'`, which overcounts); delivered orders = `COUNT(DISTINCT order_id)` unfiltered by acquisition type; month dimension = `DATE_TRUNC('month', activation_date)`. Churn counts reuse this report's deduped spine (sql/14). The two tables are aggregated independently to month grain and compared side by side — no row-level join.

![Acquisition vs churn](charts/06_acquisition_vs_churn.png)

### Trend: churn is growing faster than acquisition

**Corrected 2026-07-15:** this comparison previously read H2-24 (Jul–Dec) against H1-26 (Jan–Jun) — two different half-year *types* 18 months apart, which conflates real drift with the Mar–Jul moving-season peak that H1 halves capture and H2 halves mostly don't (§2). Restated below on two uniform, non-overlapping 12-month periods. Full audit trail in `ANOMALIES.md` C4.

| 12-month period | new customers (distinct) | FULL-churn customers (distinct) | net customer adds | FULL churns per 100 acquisitions | items delivered | items churned | net item adds |
|---|---|---|---|---|---|---|---|
| Year 1: Jul-24 → Jun-25 | 127,799 | 79,212 | +48,587 | 62.0 | 476,086 | 287,548 | +188,538 |
| Year 2: Jul-25 → Jun-26 | 166,677 | 117,870 | +48,807 | 70.7 | 627,219 | 456,866 | +170,353 |
| **YoY change** | **+30.4%** | **+48.8%** | **+0.5%** | **+8.7pp** | **+31.7%** | **+58.9%** | **−9.6%** |

- Year-over-year, churn is growing much faster than acquisition (+48.8% full-churn customers vs +30.4% new customers; +58.9% churned items vs +31.7% delivered items). Net customer adds are close to flat (+48,587 → +48,807) — the business added about the same number of net customers in Year 2 as Year 1, but needed 30% more acquisition volume and absorbed 49% more full-churn events to do it.
- Monthly acquisition roughly doubled across the full window (9,007 new customers in Jul-24 → 18,292 in Jun-26, +103%), and FULL-churn customers grew faster still (5,790 → 12,358, +113%) — both series share seasonality (peaking in moving season, May–Jul), so same-month ratios below aren't distorted by opposite seasonal phase.
- The four half-year rows below (kept for within-year granularity) still show a consistent structural drift, but only compare **same half-year type** across years — H2-24 (60.8) vs H2-25 (67.7), and H1-25 (62.4) vs H1-26 (73.0) — never the diagonal endpoints.

| half-year | new customers (event sum) | FULL-churn customers (event sum) | net customer adds | FULL churns per 100 acquisitions | items delivered | items churned | net item adds |
|---|---|---|---|---|---|---|---|
| H2-24 | 57,552 | 34,983 | +22,569 | 60.8 | 205,471 | 118,158 | +87,313 |
| H1-25 | 74,474 | 46,506 | +27,968 | 62.4 | 270,615 | 169,390 | +101,225 |
| H2-25 | 81,978 | 55,497 | +26,481 | 67.7 | 308,207 | 206,915 | +101,292 |
| H1-26 | 91,062 | 66,470 | +24,592 | 73.0 | 319,012 | 249,952 | +69,060 |

*Customer columns in this half-year table are monthly-event sums (a customer with two acquisition or two FULL-churn events in the same half is counted twice), consistent with sql/13–14's monthly grain — this is why they don't quite add up to the Year 1/Year 2 distinct-customer table above (e.g. H2-24 + H1-25 = 132,026 new-customer events vs 127,799 distinct new customers in Year 1). Item columns are unaffected — items don't have repeat-event duplication (§11 anomaly scan).*

### Churn relative to acquisition (replacement load)

Framing: **same-month ratio** (the brief's default, kept because no stronger cohort signal emerged — see robustness check below). It conflates cohorts — customers churning in month M were acquired across many earlier months — so read it as *replacement load* (how much of the month's new-customer intake is offset by full exits), not a retention probability.

- FULL-churn customers per 100 new customers rose from **62.0 in Year 1 to 70.7 in Year 2** (uniform 12-month periods; corrected 2026-07-15), peaking at 86.8 in Oct-25 on a monthly same-month basis. Read same-type-only, the half-years confirm the same drift: 60.8 → 67.7 (H2-24 → H2-25) and 62.4 → 73.0 (H1-25 → H1-26).
- **Robustness (6-month cohort lag):** since median tenure at churn is ~184 days (§1), we also computed FULL churns in M per 100 acquisitions in M−6: first-six avg 78.0 → last-six 83.1, same direction but noisier; Apr-26 breaches 100 (109.5) only because its denominator is the Oct-25 acquisition dip. The deterioration is not an artifact of the same-month framing.
- **Item grain deteriorates fastest:** churned items per 100 delivered items went **60.4 in Year 1 to 72.8 in Year 2**. Churn is intrinsically item-heavier now — churning customers exit with 2.4 → 2.6 items each — while acquisition growth is more order-shaped.

### Net customer trend (directional)

Net adds (new customers − FULL-churn customers) were **positive in all 24 months**: peak +6,476 (Aug-25), trough +1,370 (Oct-25). Cumulative net adds are **+97,394** on the distinct-customer basis (Year 1 +48,587 + Year 2 +48,807; corrected 2026-07-15) — the monthly-event-sum basis used in the half-year table above gives +101,610, higher because it double-counts customers with two acquisition or two FULL-churn events in the window (§9 side notes). Either way, the *efficiency* of growth is falling even though the net number barely moved: Year 2 netted +48,807 on 166,677 acquisitions where Year 1 netted +48,587 on 127,799 — **growth efficiency fell from 38.0 to 29.3 net adds per 100 acquisitions** (Year 1 → Year 2). *Directional only:* neither table is a point-in-time active-base snapshot; this is a flow difference (it counts re-acquired customers once per acquisition event and ignores reactivations that involve no new delivery), not a subscriber count.

![Items in vs out](charts/07_items_in_vs_out.png)

### Items in vs items out

Deliveries grew **+31.7%** while item churn grew **+58.9%** (Year 1 → Year 2, corrected 2026-07-15); **net item adds fell from ~15,712/month (Jul-24→Jun-25) to ~14,196/month (Jul-25→Jun-26), −9.6%** — the fleet still grows, but each marginal delivery buys a bit less net growth than it did a year ago.

**Oct-25 anomaly:** the worst month on every cut — an acquisition air-pocket (10,418 new customers vs 13,268 in Sep / 13,420 in Nov; 41,336 items delivered vs ~50k adjacent) with **no matching churn dip**, producing the window's floor of +1,370 net customers and an 86.8 replacement ratio. The churn side shows nothing unusual that month, so the cause sits on the acquisition/supply side (festive-calendar shift, inventory, or marketing pause?) — worth a business-side explanation.

Side notes:

- First-cycle (delivery) revenue per newly-acquired customer is essentially flat: ₹1,544–1,899 across the 24 window months (window average ₹1,679). Acquisition growth is volume-driven, not customer-mix-driven — mirroring the flat ₹505–575 average MRR per churned item (§3). (Documented ARPU pattern: `SUM(taxable_amount)` over all New+Upsell rows ÷ new customers; delivery-cycle revenue only, not ongoing MRR.)
- **8.05% of acquisition events are repeat acquisitions.** 305,066 monthly acquisition events vs 280,502 distinct new customers in the window → 24,564 events where a customer started another subscription group within the window — the win-back pattern. Coherent with the churn side, where FULL-churn *events* (203,456 month-level) exceed distinct FULL-churn customers (189,084) by 14,372 — full churn is not always terminal, and the win-back stream is material enough to manage deliberately.

*SQL: `sql/12_acquisition_health.sql`, `sql/13_acquisition_monthly.sql`, `sql/14_churn_monthly_customers.sql` · Charts: `charts/make_chart_06.py`*

---

## Data quality & caveats

- **Dedup:** 2,579 rows (0.35%) duplicated at `rnk = 1`; all metrics here keep one row per `item_ids` (latest `start_date`, then `recognised_at`). Counts elsewhere that skip this dedup will run ~0.35% high.
- **Anomaly scan came back clean:** 0 negative tenures, 0 `base_price` cast failures or blanks, 0 null/negative/implausible `total_taxable_amount_value`, 0 null `revenue_loss_month` / `post_ctd_pickup_days`. Only 9 rows (0.001%) have a null `activation_date` (excluded from tenure stats, included in totals).
- **TTO timing semantics:** a buyout's `pickup_date` is the TTO order creation date, so late-pickup metrics are structurally ~4% for TTO; the Mar-26 late-pickup finding is a returns phenomenon.
- **`revenue_loss_month` edges:** loss months before Jul-24 and after Jun-26 are incomplete because the cohort is bounded by pickup date — excluded from trend claims.
- **User counts** overlap across FULL/PARTIAL (same customer can do both within 24 months).
- Columns ignored per table documentation: `Transaction_type_detail`, `charge_till_date`, `updated_at`, `ufdiscount_config`, `activation_dates` (non-IST duplicate).
- **Acquisition table health (§9):** 16 rows (0.0007%) with null `activation_date` (fall outside the window filter by construction), 2 null `taxable_amount`, 0 negative amounts, 0 null `fur_id`. `taxable_amount` is DOUBLE — no text-cast risk (that gotcha is churn-side `base_price` only).
- **Acquisition series counts events, not people:** the monthly new-customer series counts acquisition events; summed over the window it exceeds distinct customers by 8.05% (re-acquisitions, treated as legitimate acquisition events). `COUNT(DISTINCT order_id)` per month double-counts orders whose items activate across two months — measured at 0.49% (1,971 of 402,980), immaterial.
- **Delivered items is a derived metric**, not one of the acquisition table's documented patterns: distinct `accountable_entity_id` of type `ITEM` per activation month. Valid because ITEM rows carry only the earliest recognition cycle per entity; verified zero cross-month duplication (monthly sums = window distinct = 1,103,305). Attachments (288–873/month) excluded from the items-flow comparison. Items delivered before the evolve migration may be under-represented in old months, but every month in this window is post-migration.
- **§9 revenue is delivery-cycle economics**, not MRR: ITEM/ATTACHMENT `taxable_amount` covers the first recognition cycle only, so acquisition-side revenue is not comparable to the churn side's monthly-recurring `total_taxable_amount_value`. The two are never summed or differenced in this report.
- Not answerable from these tables alone: a true churn *rate* against the active base (needs a point-in-time active-subscriber snapshot — §9's replacement-load ratio is a flow comparison, the honest substitute), city/geography, and cause-of-return — see `../2026-07-13_phase1_deep_dive/` for the cross-table treatment.

## Reproducibility

`sql/00`–`14` contain every query; `charts/make_charts.py`, `charts/make_chart_05.py`, `charts/make_chart_06.py` and `charts/make_anomaly_charts.py` regenerate all eleven charts from the query outputs (with cross-foot assertions: bucket sums and monthly sums must equal the 744,415 deduped churn total, and delivered-item sums the 1,103,305 window distinct).

**Post-publication verification:** an adversarial anomaly scan over every load-bearing number is in `ANOMALIES.md` (queries: `sql/11_anomaly_scan.sql`). It corrected two claims in this report (late-pickup duration mix, contract-end proximity statistic), refuted one explanation (3-month-contract pickup lag), and validated the rest (revenue additivity exact, duplicates immaterial at ₹75k/0.02%, legacy tenure tail fully explained by migration).

**Correction (2026-07-15):** the acquisition-vs-churn growth comparison in the headline finding and §9 originally compared H2-24 to H1-26 — mismatched half-year types 18 months apart that don't control for the Mar–Jul moving-season peak. Restated on two uniform 12-month periods (Jul-24→Jun-25 vs Jul-25→Jun-26); charts 06 and 07 regenerated to match. Full detail in `ANOMALIES.md` C4.
