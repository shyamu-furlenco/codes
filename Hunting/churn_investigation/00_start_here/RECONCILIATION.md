# Reconciliation — how the three passes relate

> Written 2026-07-27 during the folder reorganisation. Synthesised entirely from the
> three existing passes; **no new queries were run.** Where the passes disagree, this
> document says so rather than picking a winner.

**Read this before quoting any number from this investigation.**

---

## 1. Why the headline counts differ

Four different "churned items" totals appear across these folders. All four are
arithmetically correct — they measure different things.

| Number | Where | What it actually counts |
|---|---|---|
| **744,415** | phase 2 `REPORT.md` | Pickups in the **24 complete months** 2024-07-01 → 2026-06-30, after `rnk = 1` **plus** a second `QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1` |
| **834,004** | phase 3 `FINDINGS.md` §1 | `COUNT(*)` of `rnk = 1` **rows** over the table's **full history**, incl. a partial Jul-2026 (the §1 segment table sums to exactly this) |
| **830,748** | phase 3 `HANDOFF.md` | `COUNT(DISTINCT item_ids)` over the same full history — i.e. 834,004 minus ~3,256 rows of attachment fan-out |
| **831,218** | phase 3 `FINDINGS.md` §3 | Distinct `item_ids` in the billing-depth cut (`GROUP BY item_ids`, all `rnk` values, no window filter) |

**Two independent axes cause the spread:**

1. **Window.** Phase 2 clips to 24 complete months. Phase 3 takes the table's whole
   history *including an in-progress month*, so its trend chart's last point is
   structurally low and its totals are structurally higher.
2. **Grain.** An item with an attachment can produce more than one `rnk = 1` row
   (~0.3% fan-out, first measured in phase 1: 819,754 rows vs 817,013 distinct items
   on its own 24-month baseline). `COUNT(*)`, `COUNT(DISTINCT item_ids)`, and a
   `GROUP BY item_ids` therefore give three different answers on identical data.

**Practical rule:** quote **`COUNT(DISTINCT item_ids)` over a closed month range**.
That is the only construction that is stable across passes. Never quote a total that
includes the current month.

> ⚠️ Note that phase 3 is internally inconsistent on this: its own `HANDOFF.md`
> (830,748) and `FINDINGS.md` §1 (834,004) disagree. Resolving that needs a live
> re-query and is the cleanest first task for the next pass.

---

## 2. Who owns which topic

Later ≠ better. Phases 2 and 3 answered deliberately different questions — phase 3
was scoped to a **single table, no joins**, which made it *narrower*, not newer-and-
therefore-superior. Use this to find the deepest treatment of a topic.

| Topic | Deepest treatment | Note |
|---|---|---|
| Churn **rate** (vs active base) | **Phase 1** | The only pass with a denominator. Reframed "churn grew 2.6×" as "94% base growth + a Feb-26 rate breakout". Phases 2–3 cannot compute a rate at all. |
| Cohort survival curve | **Phase 1** | 33-cohort × 9-checkpoint matrix, in `agent_output/profilers.json` — never transcribed into prose. |
| Geography / city | **Phase 1** (`sql/03`) | Needs `cities` + `revenue_recognitions`. |
| Payment friction / mandate failure | **Phase 1** → [`03_payments_rca/`](../03_payments_rca/) | ₹63–97 L/mo of broken autopay mandates; spun out into its own workstream. |
| Monthly trend | **Phase 2** §2 | 24 complete months with MRR lost per month (₹106.5L → ₹233.5L). Phase 3 §2 has the same series on a partial window. |
| Time-to-churn in **days** | **Phase 2** §1 | Median 184d with full percentiles. Phase 3 measures **billing cycles** instead — a different metric, not a refinement. |
| Contract-term decomposition | **Phase 2** §8 | Requires the `items` join phase 3 forbids. Finds 3-month contracts *out-retain* 6-month (285d vs 186d) — still unexplained. |
| FULL vs PARTIAL | **Phase 2** §4 | 7 metrics × 2 segments. Phase 3 §1 reports only the split (~69/31, stable in both). |
| Price bands | **Phase 2** §5 | See contradiction #2 below. |
| Product / item mix | **Phase 2** §5 | Absolute items + ₹ lost. Phase 3 §8 gives % shares of the same ranking. |
| Care Plan / VAS | **Phase 2** §6 | Has the *direction*; phase 3 has only the attach rate. See contradiction #3. |
| **Acquisition vs churn** | **Phase 2** §9 — unique | Replacement load 62.0 → 70.7 per 100; net adds flat (+0.5%) despite +30.4% acquisition. Needs `delivered_revenue_base_query`. **Nothing else in this investigation covers growth.** |
| Data-quality audit | **Phase 2** `ANOMALIES.md` — unique | C1–C4, A1–A5. No later pass re-ran it. |
| Billing-cycle depth | **Phase 3** §3 | Only pass using `MAX(rnk)`; source of the "month-3 cliff". |
| Customer concentration | **Phase 3** §7 | Top 6.3% of customers = 26% of churned items. |
| Revenue leakage in ₹ | **Phase 3** §4 | But see contradiction #1 — the figure is not settled. |
| TTO economics | **Split** | Phase 2 has the buyout-price ÷ monthly-rent ladder by tenure; phase 3 has the ₹15.35 Cr total. Both find ~90% coupon-driven. |

---

## 3. Contradictions and caveats that cross phases

These are the reason this document exists. Each is a case where reading one folder
alone gives you a wrong or incomplete answer.

### #1 — The ₹2.0 Cr leakage figure rests on a field a prior pass flagged as unreliable
Phase 3 §4 (and its **recommendation #2**) estimates ~₹2.0 Cr of leaked rent entirely
from `post_ctd_pickup_days`. Phase 2 anomaly **A1** found that field disagrees with
`charged_till_date_from_item` on **17.7% of rows**, and that **96,581 returns flip
their on-time/late verdict** depending on which you believe. Phase 3 carries no such
caveat. **Treat ₹2.0 Cr as an unreconciled upper bound.** A pointer has been added
inline to `01_current/FINDINGS.md` §4.

### #2 — Phase 3 calls price bands impossible; phase 2 already did them
Phase 3 §10 lists price-band segmentation as unanswerable without joining `items`.
But phase 2's [`sql/05_item_and_price_bands.sql`](../02_archive/2026-07-15_phase2_behavior/sql/05_item_and_price_bands.sql)
query B banded churned items using `rental_churn_query.base_price` **with no join**,
and found a real driver: sub-₹500 items churn at median **180 days** and are 53% of
return volume, vs **243 days** for ₹1,000–1,999. Cheaper items churn ~2 months
faster. What genuinely needs `items` is banding the **active base** (the
denominator), not the churned population. Corrected inline in `FINDINGS.md` §10.

### #3 — Care Plan attach rate without its direction is misleading
Phase 3 §9 reports 65.9% Care Plan attach among churned items and ~₹2.9 Cr of VAS
revenue, with no directional claim. Phase 2 §6 measured both sides and found Care
Plan items churn **slightly faster**, not slower (returns with CP: median 181d,
19.8% churn ≤90d; without CP: 188d, 16.6%). Correlation only — but the attach rate
alone reads as a positive signal when the evidence points the other way.

### #4 — Migration flag contaminates the long-tenure tail
Phase 2 anomaly **A5**: the >5-year tenure tail is **100%** `is_migrated_for_evolve`.
Any tenure distribution that does not exclude migrated items has a fake long tail.

### #5 — Smaller anomalies worth knowing (all phase 2 `ANOMALIES.md`)
- **A2** — median **−5** paid days forfeited at pickup; 4,036 items returned >180 days early.
- **A3** — 6,306 "instant churns" of ≤14 days.
- **A4** — 2,250 duplicate `item_ids`, ₹75,197 total spread. Immaterial.
- **C2** — the "84% exit within ±30d of contract end" stat is **tautological** for month-to-month items; don't cite it.

### #6 — Structural gaps
- Phase 1 `sql/` skips **`04`**. Not a lost file: that slot was the category/product
  profiler, which failed (`INSIGHTS.md` line 67, "2 of 9 profilers failed"). Product
  category has never been properly analysed — only item *name*.
- Phase 2's four chart scripts have **100% hardcoded data** pasted from query output.
  Re-running them regenerates identical PNGs regardless of what the tables say today.
  They are figure-rebuild scripts for 2026-07-14, not live analysis.

---

## 4. What no pass has done

- Compared churned customers against the **still-active base** on price, city, plan
  tenure, or discount. Every pass profiles churners only (phase 1 got closest with
  its denominator work). This is the gap between describing *how* churn behaves and
  explaining *why* it happens.
- Product **category** (see #6).
- Any cause-of-return / qualitative signal — no pass touches return reasons.
- Reconciled the leakage figure (#1) or the 830,748/834,004 split (§1).
