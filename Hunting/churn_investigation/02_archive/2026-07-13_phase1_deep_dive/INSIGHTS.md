# Churn Deep Dive — Insights Report
**Window:** Jul-2024 → Jun-2026 (24 complete months) · **Run:** 2026-07-13 · **Source:** Databricks (`furlenco_gold.analytics.rental_churn_query` + `furlenco_silver` SMS/Furbooks tables)
**Method:** 9-dimension parallel profiling → anomaly ranking by MRR impact → independent verification of the top claims. Every number links to a reproducible query in `sql/`.

---

## The 24-month story in one paragraph

Monthly churned items grew 2.6x (18.4k → 47.7k) and MRR lost grew from ₹104 → ₹244 lakh/month — but **~94% of that is mechanical base growth** (active billed base grew 2.50x, 241k → 602k items; cohort quality actually *improved* — 2025 cohorts retain 1.2–1.9 pts better than 2024 cohorts at the same age). The real problems are: (1) a **churn-rate breakout since Feb-2026** (Jun-26 = 7.92%, the 24-month high, +0.79pp YoY), (2) a coincident **collections process break in Mar-2026**, and (3) the biggest bleed of all never shows up in churn reporting at all — a **₹482 lakh/month notional stock of unpaid RENEWAL_OVERDUE items** that neither pays nor gets picked up.

---

## Top findings (ranked by ₹ at stake × actionability)

### 1. Silent overdue bleed: ₹289–₹614 lakh/month rotting in RENEWAL_OVERDUE — invisible to churn reporting 🔴 VERIFIED
- **Live stock (2026-07-13):** 97,783 rental items in `RENEWAL_OVERDUE`; notional uncollected rent ₹614 lakh/month (item basePrice only — understates true MRR).
  - 1–30d overdue: 24,001 items / ₹132 L · 31–90d: 12,177 / ₹69 L · 91–365d: 32,031 / ₹219 L · **>1yr: 29,560 / ₹193 L** (write-off territory)
- These items never reach the churn spine (only 0.12% of churned items show >30 unpaid days) — customers who stop paying mostly never schedule a pickup. There is **zero NPA governance** on this: `plans.currently_npa` covers 0% of the rental book (plan_id is NULL on all FURLENCO_RENTAL items).
- **Action:** recover-or-retrieve program on the 31–365d band (44k items, ₹289 L/month): dunning → settlement offer → forced pickup. Even the pickup-only outcome frees inventory for re-rent.
- SQL: `sql/09_verification_overdue_stock.sql` (V1), `sql/06_payment_friction_overdue.sql`

### 2. Churn-rate breakout since Feb-2026 — Jun-26 is the 24-month high, network-wide 🔴
- Item churn rate: trough plateau 6.72% (Aug-25→Jan-26) → 7.75% avg Q2-26 → **7.92% Jun-26** (+0.79pp YoY, beyond the repeatable Apr–Jul seasonality of ~+0.8pp). All 13 major cities elevated; Mumbai worst (+1.38pp), Pune at a 24-month high (8.77%), Hyderabad 9.34%.
- Costing **₹21–30 lakh/month extra** vs trough run-rate, widening monthly. The entire 2025 rate improvement has evaporated (FULL-user churn rate back to 7.35%).
- SQL: `sql/01_churn_rate_denominator.sql`, `sql/03_churn_by_city.sql`

### 3. Collections/returns process break in Mar-2026 🔴 VERIFIED
- Share of churned items picked up *after* the paid period ended: stable ~23% (Jul-25→Jan-26) → **33.4% in Mar-26**, holding at ~33% since. Unpaid revenue at churn tripled: ₹5 → ₹14.5 lakh/month. Monthly inflow into stuck RENEWAL_OVERDUE doubled (~2.8k → 6–11k items/month).
- A discrete process/policy change is implicated (dunning, grace period, or pickup logistics). It feeds both #1's stock and plausibly #2's rate spike. **First question for the team: what changed in collections/returns around Mar-2026?**
- SQL: `sql/09_verification_overdue_stock.sql` (V2)

### 4. Broken autopay mandates: ₹63–97 lakh/month behind failing pulls 🟠 most immediately actionable
- 17,280 autopay-ENABLED items are currently unpaid (₹97 L/month notional); the fresh, clearly retry-able 1–90d slice is 11,464 items / ₹63 L/month. Mandates exist — the pulls are failing or not being retried. This is a dunning/retry engineering fix, not a retention persuasion problem.
- Related: non-autopay customers churn at ~1.5x autopay (8.3% vs 5.4%/month) and carry 77% of churned MRR — autopay conversion is the largest single retention lever (up to ~₹58 L/month, upper bound, self-selection caveat).
- SQL: `sql/06_payment_friction_overdue.sql`

### 5. Month 2–3 churn wall: the modal exit is right after delivery, not at renewal 🟠
- Month 2 is the single most common churn tenure (13.5% of all churn); months 2–3 = 24.6% (₹948 L over 24m, ~₹39.5 L/month); ~50% of all churn happens by month 6; only 6.9% at the month-12 renewal. These early churners abandon a median 17 paid-but-unused days — post-delivery dissatisfaction / trial behavior, not price-at-renewal.
- **Action:** onboarding/quality intervention in the first 60 days beats any renewal-time play on volume. Halving the month-2–3 wall saves ~₹20 L/month.
- SQL: `sql/02_tenure_at_churn.sql`, `sql/05_cohort_retention.sql`

### 6. First partial return = best-timed save trigger 🟡
- 72% of partial churners eventually fully exit (median gap 118 days; relative risk 1.8x at 1 month, decaying to 1.15x at 6 — the intervention window is 30–60 days). Sharpest segment: customers left with **exactly one item** after a partial return full-churn at 13–20% the next month vs ~6% baseline (~900 users/month). Each monthly first-partial cohort holds ₹49–58 L of live MRR, ~45% gone within 6 months.
- SQL: `sql/08_partial_to_full.sql`

### 7. Watch-list (medium confidence)
- **Anniversary wall + mega-cohorts:** 10–12% of month-11–13 survivors exit in the window; the two largest-ever cohorts (Jul/Aug-25, ~57k items each) cross it **Aug–Sep-26** just as intake runs 14% below peak — expect a ~₹27 L churn bulge and a net-adds squeeze. Pre-emptive renewal offers should land Jul-Aug-26.
- **Churn moved down-market:** churned items went from 13% pricier than base (Jul-24) to 3% cheaper (Jun-26); sub-₹1,000 items now carry 78% of lost MRR.
- **TTO drifting earlier and priced regressively:** pre-12-month TTO share 55% → 63%, cannibalizing the stickiest customers; high-value TTOs recover only 53% of a renewal year vs 92% for low-value. Repricing headroom ~₹8 L/month.
- SQL: `sql/05_cohort_retention.sql`, `sql/07_value_band_tto.sql`

---

## Recommended action order (impact × effort)
1. **Diagnose the Mar-26 process change** (#3) — one conversation with collections/ops may explain #2 as well.
2. **Autopay mandate retry/dunning fix** (#4) — ₹63 L/month, engineering-only.
3. **Recover-or-retrieve on 31–365d overdue stock** (#1) — ₹289 L/month at stake + inventory freed.
4. **First-60-days onboarding intervention** (#5) and **single-item-left save trigger** (#6) — the two highest-precision retention plays.
5. **Pre-anniversary offers for Jul/Aug-25 cohorts, landing Jul-Aug-26** (#7).

## Data-quality caveats (carry into any follow-up)
- `items.tenure_end_date` rolls forward on renewal — use `activation_date → pickup_date` for tenure at churn.
- `plans` NPA flags cover 0% of the rental book; proxy NPA via `items.state='RENEWAL_OVERDUE'` + days past `charged_till_date`.
- Churn spine has ~0.3% row fan-out at rnk=1 → always `COUNT(DISTINCT item_ids)` / QUALIFY dedupe.
- Overdue notionals use `pricing_details:basePrice` (item-only) → understate true MRR; churn MRR uses `total_taxable_amount_value` (item+attachment+VAS).
- Autopay churn gap is directional (self-selection); TTO GST treatment unverified.
- Category/product and acquisition-trend dimensions did not complete (2 of 9 profilers failed) — worth a follow-up pass.

## Reproducibility
- `sql/00`–`09` — every query behind every number, date-parameterised.
- `phase1/profilers.json` + `phase1/synthesis.json` — full structured outputs of the profiling sweep.
- `METHODOLOGY.md` — the procedure, reusable as the template for the autonomous insight system.
