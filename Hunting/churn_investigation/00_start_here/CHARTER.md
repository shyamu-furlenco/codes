# Churn Deep Dive (24 months) → Template for Autonomous Insight System

> **Status: executed. Kept because it is the charter for the whole investigation, not just phase 1.**
> Written 2026-07-13 as the scoping doc for what became phases 1–3; all five execution phases below were delivered.
> Two things in it are now known to be wrong:
> 1. **The spine table is `furlenco_gold.analytics.rental_churn_query`**, *not* the `churn_unified_analytics` view named in "Existing assets" below. Corrected during Phase 0 — see [`METHODOLOGY.md`](METHODOLOGY.md) and the archived `notes_phase0.md`.
> 2. **The Phase 4 deliverable path `Hunting/churn_deep_dive/` was never used.** The actual layout is this folder — see the top-level [`README.md`](../README.md).

## Context

Higher-level goal: build a system that autonomously analyzes Furlenco's rental data and surfaces insights that increase revenue or decrease cost. Agreed approach: **prove the loop manually first** with one deep dive, then use it as the template for automation.

Decisions made with the user:
- **Metric:** Churn / retention (direct revenue lever, richest existing assets)
- **Window:** Last 24 months (tenure = 12 months, so 24m covers a full renewal cycle)
- **Grains:** All — item-level (partial), customer-level (full), attachment, TTO buyout
- **Style:** Fully exploratory — profile broadly, let anomalies decide where to dig
- **Platform:** Databricks (`furlenco_silver` catalog, read-only via MCP `run_sql`)
- **Deliverable:** Written insight report + parameterised, reusable SQL saved in the repo

## Existing assets to reuse (do NOT rewrite from scratch)

| Asset | Use |
|---|---|
| `furlenco_gold.analytics.churn_unified_analytics` (gold view; staging at `furlenco_analytics.materialized_tables.churn_unified_analytics_staging`) | Production churn spine: `churn_flag` FULL/PARTIAL/ACTIVE, `revenue_loss_month`, transaction type (return vs TTO). Primary starting dataset. |
| `Databricks/churn_unified_analytics/churn_unified_analytics_notebook.sql` | The SQL behind the gold view — read to understand exact churn logic before querying |
| `furbooks automation/REVENUE_BRIDGE_COMPONENTS.md` (Components 6/7/8, TTO) | Authoritative churn definition: RR cycle in M absent in M+1 + confirmed return; partial vs full via remaining M+1 cycles |
| `Hunting/cohort_retention.py` | Monthly activation cohorts, retention at months 1–24 ("churn cliff" finder) |
| `Hunting/segmentation_analysis.py` | `actual_tenure_months` (activation → pickup) segmentation |
| `Hunting/mrr_24m.py` | 24-month MRR baseline from RR `taxableAmount` |
| `renewal_ledger/npa_bucket_classification.sql` | NPA/overdue overlap with churn |

Key silver tables: `furlenco_silver.furbooks_evolve.revenue_recognitions`, `furlenco_silver.order_management_systems_evolve.{items, return_items, returns, plans, renewals, rent_to_purchase_items}`.

**Known discrepancy to resolve first:** REVENUE_BRIDGE_COMPONENTS.md keys churn on `return_items.state = 'COMPLETED'`, but `ReturnItemState` enum has no COMPLETED (that's on parent `returns`); production SQL uses `state != 'CANCELLED'`. Validate against live data and document which is correct.

## Execution Phases

### Phase 0 — Validate the churn spine (½ session)
1. `DESCRIBE` + sample the gold churn view; check freshness and 24-month coverage.
2. Reconcile the `return_items.state` discrepancy with live data (distribution of states among churned entities).
3. Sanity identity check: Total pickups = Partial + Full churn per month.

### Phase 1 — Broad profiling (the "look everywhere" pass)
Run wide, cheap aggregate queries (monthly grain, 24 months) across every dimension available, looking for anomalies, trends, and cliffs — not testing pre-set hypotheses:
- Churn counts & MRR lost per month, split by FULL/PARTIAL/TTO, item vs attachment
- Churn **rate** (churned / active base) — absolute counts mislead when the base moves
- Cuts: city, product category, tenure-month-at-churn, plan tenure length, cohort (activation month), discount presence, NPA/overdue status before churn, swap/VAS history, order value band
- Retention/survival curve by activation cohort (reuse `cohort_retention.py` logic) — locate the churn cliff relative to the month-12 renewal point

### Phase 2 — Anomaly-guided drill-downs
Rank Phase 1 anomalies by estimated revenue impact (MRR lost/at stake), then drill into the top 3–5. Examples of drill-downs (chosen by data, not upfront): why a specific cohort/city/category over-churns, behavior in the 1–3 months preceding churn (renewal overdue, payment friction, partial returns as a leading indicator of full churn), month-12 renewal cliff decomposition.

### Phase 3 — Quantify & recommend
For each surviving finding: size it in ₹ MRR terms, state the confidence/caveats, and translate into an action the team could take (e.g., pre-renewal intervention window, category pricing, cohort targeting).

### Phase 4 — Deliverables
Create `Hunting/churn_deep_dive/` *(not what happened — see [`../README.md`](../README.md) for the actual layout)*:
- `INSIGHTS.md` — findings report: top insights ranked by revenue impact, each with the number, the evidence, and a recommended action
- `sql/` — one parameterised `.sql` file per analysis (date-window parameterised), each with a header comment stating what it computes — these become the query library for the future autonomous system
- `METHODOLOGY.md` — short doc capturing the exploratory procedure itself (profile → rank anomalies → drill → quantify), which is the template the autonomous system will later mechanize

## Rules that apply throughout
- Databricks reads unrestricted; **no writes** anywhere except workspace path `/Users/shyamu.yadav@furlenco.com/` (none planned — this is read-only analysis + local files)
- RR filters always: `deleted_at IS NULL`, `state IN ('PROCESSED','FUTURE')` for revenue, `vertical='FURLENCO_RENTAL'`, exclude CANCELLED/INVALIDATED for cycle-presence
- Push date/state filters into first CTE; monthly aggregates, no row dumps; `QUALIFY` allowed on Databricks
- UTC→IST conversion on timestamps; `get_json_object(monetary_components, '$.taxableAmount')` with COALESCE

## Verification
- Phase 0 identity check (pickups = partial + full) must hold before trusting any downstream cut
- Cross-check monthly churn MRR totals against the existing gold view / revenue bridge numbers
- Every insight in `INSIGHTS.md` must link to the exact SQL file that reproduces it

## After this (future work, not in this plan)
Use `METHODOLOGY.md` + the SQL library to design the autonomous system: scheduled agent (cron/Databricks job) that reruns the library, detects deviations, drills down agentically, and posts a digest (Slack MCP is available). That is a separate follow-up plan.
