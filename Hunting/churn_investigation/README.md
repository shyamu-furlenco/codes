# Churn Investigation — Index

Three successive passes at the same underlying question (why customers churn / where revenue
is lost at churn), each rebuilding on lessons from the last. **`phase3_behaviour_current/` is
the current source of truth** — read its own `SESSION_HANDOFF.md` first.

## phase1_deep_dive/ (2026-07-13, superseded)
First deep dive — established the methodology (`METHODOLOGY.md`): find the production churn
spine, validate it, establish the denominator, then profile broadly. Produced `INSIGHTS.md`
and the payment-failure RCA. Also holds `churn_deep_dive_plan.md`, the original scoping doc for
this whole investigation (24-month window, all grains, template for a future autonomous
insight system).

## phase2_behavior/ (2026-07-15, superseded)
Second pass, run against `rental_churn_query` × `delivered_revenue_base_query` jointly —
churn and acquisition analyzed together at month grain. See `REPORT.md` for headline findings
and `charts/` for the generated visuals.

## phase3_behaviour_current/ (2026-07-22, current)
Rebuilt per an explicit scope change: **use only `rental_churn_query`, no other table joined**
(see `SESSION_HANDOFF.md`). Because the source table contains only churned items, this phase
also documents what a single-table view *cannot* answer (churn rate, survival, geography,
price bands — see `customer_lifecycle_retention_findings.md` §10). `customer_lifecycle_model.sql`
is the older multi-table per-subscription model, kept as-is (out of the single-table scope,
not part of the rebuild).
