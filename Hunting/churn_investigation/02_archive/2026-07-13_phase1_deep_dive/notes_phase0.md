# Phase 0 — Churn Spine Validation (2026-07-13)

## Spine
`furlenco_gold.analytics.rental_churn_query` (gold view over the churn pipeline; the
`churn_unified_analytics` name in `Databricks/churn_unified_analytics/` is the same logic —
this view is the one that exists in the workspace). Refreshed 2026-07-13 12:48 IST.
Coverage: revenue_loss_month 2023-10 → 2026-08. Fully spans the 24m window Jul-2024 → Jun-2026.

## Validation results
1. **Freshness/coverage**: OK (above).
2. **`return_items.state` discrepancy resolved**: live data shows churned return-items are
   >99.99% `COMPLETED` (only 20 items `PENDING` in 24m). DATA_DICTIONARY's ReturnItemState enum
   (no COMPLETED) is outdated. Production filter `state != 'CANCELLED'` is equivalent in practice.
3. **Identity check**: FULL + PARTIAL = total churned items holds for all 24 months.
4. **Grain caveat**: at rnk=1, 819,754 rows vs 817,013 distinct items (~0.3% fan-out from the
   attachment join). All counts must be COUNT(DISTINCT item_ids).

## Baseline (24 months, Jul-2024 → Jun-2026)
- Monthly churned items: 18,409 (Jul-24) → 30,760 (Jun-25) → 47,729 (Jun-26) — **~2.6x in 24m**
- MRR lost: ₹103.6 lakh/mo → ₹156.5 → ₹244.1 lakh/mo
- FULL:PARTIAL stable ≈ 69:31 across the window
- FULL-churn customers: 5,785/mo → 13,229/mo
- TTO buyouts ≈ 3.5% of churned items
- Open question for Phase 1: rate deterioration vs base growth (denominator needed)

SQL: `sql/00_monthly_churn_trend.sql`
