# Insight-Mining Methodology (proven on churn, 2026-07-13)

This is the procedure the churn deep dive followed. It is the template the future
**autonomous insight system** should mechanize — each step maps to an agent stage.

## The loop

1. **Pick the metric spine** — find (don't build) the production table closest to the metric
   (here: `furlenco_gold.analytics.rental_churn_query`). Validate before trusting:
   freshness, window coverage, grain/fan-out, definition vs docs, an internal identity check
   (FULL + PARTIAL = total).
2. **Establish the denominator first** — raw counts mislead when the base moves. The single
   most valuable Phase-1 query was the active-base series that turned "churn grew 2.6x" into
   "94% base growth + a Feb-26 rate breakout".
3. **Broad parallel profiling** — one agent per dimension, all independent, structured output
   (summary, key numbers, anomalies with ₹-impact arithmetic, exact SQL, caveats).
   Dimensions used: rate/denominator, tenure-at-event, geography, category, cohort survival,
   payment friction, value band, leading indicators, trend decomposition.
4. **Synthesize with a barrier** — one agent sees ALL dimension outputs, reconciles
   contradictions (e.g. "cohorts fine but rate rising" → the bleed is outside the spine),
   dedupes anomalies, ranks by MRR × actionability × confidence, proposes drill-downs.
5. **Verify the top claims independently** — re-run the biggest numbers with fresh,
   simple queries before reporting (both top claims survived verification here).
6. **Report** — insights ranked by ₹, each with its arithmetic, its caveats, and a link to
   the exact SQL that reproduces it.

## What made it work (encode these in the autonomous system)

- **Structured output contracts** (JSON schema per agent) — findings compose mechanically.
- **Shared context block** — table grains, dedupe rules, filters, tool quirks given to every
  agent identically; prevents 9 agents rediscovering the same pitfalls.
- **₹-impact arithmetic required per anomaly** — forces comparability and kills trivia.
- **Anomaly ≠ trend restatement** — synthesis explicitly kills "the base grew" findings.
- **Caveat propagation** — data-quality traps found by one agent (tenure_end_date rolls
  forward, plans NPA coverage = 0%) are carried into the final report.

## Databricks/tooling gotchas (save future agents an hour each)

- MCP `run_sql`: CAST DATE/TIMESTAMP outputs to STRING (JSON serialization fails);
  wrap ROUND() in CAST(... AS DOUBLE); SELECT * blocked; 30s timeout → aggregate + filter
  in first CTE; split by month-range if timing out.
- Churn spine: always `rnk = 1` + `COUNT(DISTINCT item_ids)` (0.3% fan-out).
- `revenue_recognitions`: always `deleted_at IS NULL`, `vertical='FURLENCO_RENTAL'`,
  filter `start_date` early; cycles are 99.9% monthly (27–30d).
- Active base for month M: distinct ITEM entities with a PROCESSED/FUTURE cycle starting in M.
- Gold catalog objects may have different names than repo notebooks suggest
  (`rental_churn_query`, not `churn_unified_analytics`) — browse the catalog first.

## Next step toward the autonomous system

Wrap steps 2–6 in a scheduled workflow (monthly): rerun the [`sql/`](../02_archive/2026-07-13_phase1_deep_dive/sql/) library → diff vs prior
month → any metric deviating > threshold triggers an agentic drill-down using the
dimension-agent prompts → post digest to Slack. The prompts and schemas from this run are in
[`02_archive/2026-07-13_phase1_deep_dive/agent_output/`](../02_archive/2026-07-13_phase1_deep_dive/agent_output/)
and the workflow script is preserved in the session workflows directory.
