# long_stayer_activities

Databricks notebook `/Users/shyamu.yadav@furlenco.com/churn modeling/churn_15d/long_stayer_activities` (15 cells).

**Question:** what do rental customers who joined in 2024-2025, never placed a return request, and are still renting and paying 1+ year later do, compared with customers who leave?

- Part A (first year): long-stayers vs year-1 churners, in 60-day windows after joining. A churner counts in a window only if still with us for the whole window.
- Part B (Aug-Nov 2026): long-stayers vs long-tenure leavers (365+ days, first return request ever). Covers the 90 days (SMS, payments, tickets, NPS) and 30 days (MoEngage app) before the request or reference day.

## Files
- `nb/`: notebook cells. `cNN.py` are code cells, `mNN.md` are markdown cells, and `c03.py` + `c03b.py` form one cell.
- `build_nb.py`: assembles `cells.json` and `long_stayer_activities.py` (Databricks SOURCE format).
- `ws_import.py`: imports or exports the notebook through the workspace API. A plain import never overwrites. A replace needs the expected current file and refuses if the notebook was edited in Databricks.
- `sql/` + `pull.py`: local pulls that mirror each Spark read (same filters and columns) into `data/*.pkl`, for testing the pandas logic.
- `checks/run_all.py`: runs every cell's pandas part on the pulls and saves the chart. `checks/check_prepay_runup.py` and `checks/check_app_quiet.py` are the robustness checks behind the findings: prepay split by length, churner run-up gap, and the app a month earlier. Set `LS_DATA` to the folder holding the pulls.
- `sql/app.sql` is not kept, because it held a 27k user-id list (the Part B customers). It is the MoEngage per-customer, event and IST-day count for those users, from 30-Jun-2026.

## Robustness checks (01-Dec-2026 data)
- **Prepay:** the first-year 1.8x for "paid ahead 3+ months" came mostly from 6- and 12-month prepays, which make leaving inside year 1 almost impossible. 3-month prepays: 8.8% vs 7.7%. The findings now say "mostly by construction".
- **Churner run-up:** churners must now stay 30 days after a window (`CHURNER_GAP_DAYS`). Tickets moved 0.50 -> 0.52x and late fees 0.61 -> 0.65x, so those gaps hold.
- **App:** days 31-60 before the reference day, no app use is 32.3% vs 29.7%. "Stayers are quiet" was really "leavers get active in their last 30 days", and the findings say so.
- **Joining-month mix:** reweighting churners to long-stayers' joining months changes nothing material. The exception is autopay on: 39.6% vs 37.5%.

## Test status
All pandas logic was run locally on pulls of 01-Dec-2026 data, under pandas 3.1 and numpy 2.4. The Spark read lines were not run locally, because Databricks Connect here has no serverless support, so their first run is in Databricks. The workspace notebook was checked to equal `long_stayer_activities.py` after import.
