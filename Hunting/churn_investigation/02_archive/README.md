# Archive — frozen passes

Each folder is a completed pass, named for the date it was finished. **Do not edit
the analysis in here.** Each is internally self-consistent as of its own date; a
partial update would silently break that. The only edits permitted are repairing a
broken cross-reference.

| Folder | Date | Read it for |
|---|---|---|
| `2026-07-13_phase1_deep_dive/` | 2026-07-13 | The **only pass with a denominator** — churn *rate*, cohort survival, and geography exist nowhere else. `INSIGHTS.md` is the write-up; `agent_output/profilers.json` holds evidence tables (24-month rate matrix, 33-cohort survival matrix) that were **never transcribed into prose**. |
| `2026-07-15_phase2_behavior/` | 2026-07-15 | The deepest treatment of most behavioural topics, plus two things unique in this whole investigation: **§9 acquisition-vs-churn** (the only growth analysis) and **`ANOMALIES.md`** (the only data-quality audit — its findings still qualify the current pass). |

**Superseded ≠ wrong.** The current pass was scoped to a single table with no joins,
which made it *narrower*. Several topics are still best answered from here — see
[`../00_start_here/RECONCILIATION.md`](../00_start_here/RECONCILIATION.md) §2.

**Two things not to trust in here:**
- `2026-07-15_phase2_behavior/charts/*.py` have **100% hardcoded data** pasted from
  2026-07-14 query output. Re-running them cannot refresh anything; they rebuild the
  same PNGs regardless of what the tables say today.
- `2026-07-13_phase1_deep_dive/sql/` skips `04`. That slot was the category/product
  profiler, which failed — product **category** has never been analysed.
