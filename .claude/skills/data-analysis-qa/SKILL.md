---
name: data-analysis-qa
description: Use when reviewing a finished data analysis, report, dashboard, or set of findings before it is presented or acted on — checking whether a trend is a real rate or just raw-volume growth, whether a "driver" was measured only among people who already had the outcome, whether conflicting numbers from different sources were reconciled instead of blended or cherry-picked, whether join/log duplicates were dismissed without being measured, and whether a proposed query or fix is actually feasible at real data scale.
---

# Data Analysis QA

## Overview

Reviews the **method** behind a finished analysis — not the code that produced it. A query
can be syntactically correct and still support a wrong conclusion. This skill catches that
gap before it reaches a decision-maker.

For SQL/PySpark code bugs (joins, dead code, performance), use `sql-intelligence` instead.
For cross-system data mismatches (SMS vs Furbooks), use `reconcile` instead. This sits one
layer up: given the numbers, does the *conclusion* actually follow?

## When to Use

- Someone hands you a report/dashboard and asks "does this look right?" or "can we present this?"
- You just finished an analysis and are about to state the conclusion
- A number or recommendation feels bigger/more certain than the evidence shown
- Two sources or passes produced different numbers for the same metric

## The 8 checks — go through all of them, every time

Baseline testing (two synthetic reports, one under time/authority/sunk-cost pressure — "just
check formatting, no time to reopen methodology") showed a capable reviewer without a
checklist still misses 2–3 of these per pass, a **different** subset each time. The value
here is completeness across a fixed set, not catching something nobody could see.

| # | Check | Wrong looks like | Right looks like |
|---|---|---|---|
| 1 | **Rate vs. volume** | "X grew 180%" from two raw counts, no base population | X expressed against its base, or explicitly flagged as volume-only |
| 2 | **Selection bias** | A "driver" measured only among people who already had the outcome (days-to-cancel *among cancellers*) | Compared as a rate across the full population, incl. those without the outcome |
| 3 | **Unreconciled sources** | Two pipelines disagree; the bigger/more convenient number is quoted, or both blended into a vague range | Discrepancy stated explicitly or reported as an open range with a caveat — never silently resolved |
| 4 | **Grain / fan-out** | Duplicate rows dismissed as "rare" or "consistent" with no count | Duplicate rate actually measured and shown immaterial, or corrected for |
| 5 | **Feasibility** | Proposed query won't run at real scale (cross joins, no join key, no partition filter), or depends on unbuilt infra | Checked against real table sizes; unbuilt dependencies called out |
| 6 | **Complexity fit** | Proposed fix is far over/under-scoped for the decision it supports | Solution complexity matches the stakes and certainty of the finding |
| 7 | **Causal overreach** | Correlational finding stated with causal language ("X is making Y worse") | Language matches what the data supports — no causal claim without a controlled comparison |
| 8 | **Confounds** | Multiple "independent drivers" never checked against each other | At least a note on whether the drivers overlap (same segment/customers) |

## Output Format

Report the status of **all 8 checks**, not just the ones with findings — a check marked
clean is evidence it was actually considered, not silently skipped.

```
## Analysis QA
Checks: [1] rate-vs-volume ✗ | [2] selection-bias ✗ | [3] unreconciled-sources ✓ clean
        | [4] fan-out ✗ | [5] feasibility ✗ | [6] complexity-fit ✗(minor)
        | [7] causal-overreach ✗ | [8] confounds ✗

### 🔴 Blocking (N) — would drive a wrong decision if unfixed
**[1] <check name>** — <where in the report>
What's wrong, and the wrong decision it would cause.
Fix: what to check or restate instead.

### 🟡 Should fix (N) / 🟢 Minor (N)
Summary: N findings · presentable as-is? yes/no, with conditions
```

## Common Mistakes

- Treating **share of outcome** (68% of cancellations are Basic plan) as **rate of outcome**
  (Basic's cancellation rate) — only the same if Basic's share of the total population is
  also ~68%.
- Accepting "rare enough to ignore" for a data-quality issue with no number attached.
- Presenting a range built from two disagreeing sources as if the disagreement itself
  weren't the finding worth reporting.
- Skipping #5 because the report is "about the numbers, not the code" — a recommendation
  to ship a query is still a claim that it will run.
- Skipping #8 on a report with 3+ "drivers" — untested overlap means recommendations could
  be redundant or contradictory in practice.
