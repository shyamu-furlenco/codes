# Payments RCA — recurring-payment failure

**This is not churn analysis.** It is a separate workstream that was filed inside the
phase-1 churn folder until the 2026-07-27 reorganisation.

`payment_failure_rca.md` is a 12-option solution-architecture doc for reducing UPI
Autopay / eMandate failures, built on a dataset of **16,846 failed transactions
across 124 distinct failure reasons, worth ₹94.16 L**. Options are grouped into
technical/gateway fixes, insufficient-balance prevention, mandate lifecycle, and
cause-agnostic recovery, with a head-to-head comparison and a two-track
recommendation.

**Why it exists:** it descends from phase-1 `INSIGHTS.md` finding #4 — ₹63–97 L/mo of
revenue lost to broken autopay mandates.

**Status: open.** All 12 options are unbuilt, each with a "first step" query attached.
It contains **no SQL and no Databricks tables** — its input was a payments export.
It is also the only content in this investigation that phases 2 and 3 never
superseded.
