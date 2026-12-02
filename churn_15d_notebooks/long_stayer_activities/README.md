# long_stayer_activities

Databricks notebook `/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/long_stayer_activities` (15 cells).

**Question:** what do rental customers who joined in 2024-2025, never placed a return request, and are still renting and paying 1+ year later do, compared with customers who leave?

- Part A (first year): long-stayers vs year-1 churners, in 60-day windows after joining. A churner counts in a window only if still with us for the whole window.
- Part B (Aug-Nov 2026): long-stayers vs long-tenure leavers (365+ days, first return request ever). Covers the 90 days (SMS, payments, tickets, NPS) and 30 days (MoEngage app) before the request or reference day.

## Files
- `nb/`: notebook cells. `cNN.py` are code cells, `mNN.md` are markdown cells, and `c03.py` + `c03b.py` form one cell.
- `build_nb.py`: assembles `cells.json` and `long_stayer_activities.py` (Databricks SOURCE format).
- `ws_import.py`: imports or exports the notebook through the workspace API (import never overwrites).
- `sql/` + `pull.py`: local pulls that mirror each Spark read (same filters and columns) for testing the pandas logic.
- `load_c03.py`, `load_c04.py`, `t1.py`-`t5.py`: local test harness. Each runs the cells' pandas part on the pulls. `x1.py` is the joining-month reweighting check.
- `sql/app.sql` is not kept, because it held a 27k user-id list. Regenerate it from `B` in `t3.py` (see `t4.py` / the session notes).

## Test status
The pandas logic was run locally on pulls from 01-Dec-2026 data, under pandas 3.1 / numpy 2.4. The Spark read lines were not run locally, because Databricks Connect here has no serverless support. Their first run is in Databricks.
