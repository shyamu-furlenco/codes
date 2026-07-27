# Churn Investigation

Why Furlenco rental customers leave, and where revenue is lost when they do.
Three passes at the same question (2026-07-13 → 2026-07-22) plus one spin-off
payments workstream. Reorganised 2026-07-27.

---

## Start here

| If you want… | Read | ~Time |
|---|---|---|
| **The current answer** | [`01_current/FINDINGS.md`](01_current/FINDINGS.md) | 10 min |
| **Which numbers to actually trust** | [`00_start_here/RECONCILIATION.md`](00_start_here/RECONCILIATION.md) | 5 min |
| To pick up where the last session stopped | [`01_current/HANDOFF.md`](01_current/HANDOFF.md) | 3 min |
| To run a query yourself | [`00_start_here/TABLES.md`](00_start_here/TABLES.md), then [`01_current/sql/`](01_current/sql/) | 5 min |
| To rerun this method on a different metric | [`00_start_here/METHODOLOGY.md`](00_start_here/METHODOLOGY.md) | 5 min |
| Why the investigation was scoped this way | [`00_start_here/CHARTER.md`](00_start_here/CHARTER.md) | 5 min |

> ### ⚠️ Before quoting any number
> The three passes used **different windows and different dedup rules**, so they
> report different totals for the same thing — 744,415, 830,748, 834,004 and 831,218
> "churned items" are each correct under their own definition. Two findings in the
> current pass are also qualified by a data-quality anomaly discovered in an earlier
> one. All of it is laid out in
> **[`RECONCILIATION.md`](00_start_here/RECONCILIATION.md)** — a 5-minute read that
> prevents a wrong number reaching a stakeholder.

---

## Layout

```
00_start_here/   Cross-phase: charter, method, table reference, reconciliation
01_current/      The live pass (today: the 2026-07-22 single-table rebuild)
02_archive/      Superseded passes, frozen and dated
03_payments_rca/ Autopay/eMandate failure RCA — a separate workstream
```

| Folder | Date | Source tables | Status |
|---|---|---|---|
| [`01_current/`](01_current/) | 2026-07-22 | `rental_churn_query` **only** | **Live.** Deliberately single-table, so it is *narrower* than phase 2 — not strictly newer-and-better. |
| [`02_archive/2026-07-15_phase2_behavior/`](02_archive/2026-07-15_phase2_behavior/) | 2026-07-15 | churn × acquisition | Frozen. Still owns the deepest treatment of ~8 topics, and the **only** growth analysis and data-quality audit. |
| [`02_archive/2026-07-13_phase1_deep_dive/`](02_archive/2026-07-13_phase1_deep_dive/) | 2026-07-13 | 5 tables | Frozen. The **only** pass with a denominator — so the only source of a churn *rate*, survival curve, or geography cut. |
| [`03_payments_rca/`](03_payments_rca/) | 2026-07-13 | none (payments CSV) | Open. 12 unbuilt options; never superseded. |

---

## Headline findings (current pass, as of 2026-07-22)

Churn is overwhelmingly **voluntary return, not conversion**: 96.3% returns vs 3.7%
TTO buyout, and 68.9% is FULL churn — the whole customer, not one item.

| | |
|---|---|
| **Timing** | Only 4.8% churn in billing cycles 1–2, then a **month-3 cliff** takes 22.1%. Intervention window is cycles 2–3. |
| **Direction** | Volume up ~60% (Mar'25 → May'26) with the FULL/PARTIAL mix flat — more customers leaving, same way. |
| **Concentration** | Top **6.3%** of customers (10+ items) drive **26%** of churned items — likely bulk/B2B. |
| **Product** | Fridge + washing machine = **12.4%** of churn and leave earlier than average. |
| **Price** *(phase 2)* | Sub-₹500 items churn at median **180d** vs **243d** for ₹1,000–1,999 — cheap churns ~2 months faster. |
| **Autopay** | Not protective: autopay churners leave **sooner** (238 vs 281 days). |
| **TTO** | **89.2%** of buyouts use a coupon — conversion is a pricing lever, not organic. |
| **Growth** *(phase 2)* | Acquisition +30.4% but FULL-churn customers +48.8% → **net adds flat (+0.5%)**. Replacement load 62.0 → 70.7 per 100. |
| **Leakage** | ~28% of returns picked up after the paid period → ~₹2.0 Cr. ⚠️ **Unreconciled** — see [RECONCILIATION #1](00_start_here/RECONCILIATION.md). |

**The honest limit:** every pass profiles *churners*. None compares them against the
still-active base, so this describes **how churn behaves**, not **why it happens**.
Closing that gap is the natural next pass — see
[`RECONCILIATION.md` §4](00_start_here/RECONCILIATION.md) and
[`01_current/sql/multi_table_model.sql`](01_current/sql/multi_table_model.sql),
which is already written for it.

---

## Conventions

- **`01_current/` is the only folder whose analysis is edited.** `02_archive/` is
  frozen — internally self-consistent as of its own date, and touched only to repair
  a broken link.
- **Promoting a new pass:** `git mv 01_current 02_archive/<YYYY-MM-DD>_phaseN`, then
  create a fresh `01_current/`. Status lives in the folder name; the phase identity
  lives in the file headers. Nothing else needs updating.
- **Table names, grain and dedup rules** have one home:
  [`00_start_here/TABLES.md`](00_start_here/TABLES.md). Don't restate them per-pass.
- Numbers cited across folders must go through
  [`RECONCILIATION.md`](00_start_here/RECONCILIATION.md).
