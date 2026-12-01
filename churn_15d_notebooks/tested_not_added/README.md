# Feature blocks tested and not added (01-Dec-2026)

Tested against v11.1 with the rule set before testing: within-day PR-AUC better on at least 3 of 4 folds and no metric worse
for the best model. Local test on August and July + August joiners, weekly scoring days 14-84.

| Block | Features | Result |
|---|---|---|
| `block_return_attempts.py` | cancelled return requests (not reschedules), days since the last one, retention offers accepted | Too rare (0.2-0.4% of rows); changes of about ±0.002 in both directions; logistic regression worse on most folds |
| `block_payment_health.py` | autopay active / switched off, failed and expired rent payments, days since rent last paid | Local test (data to 23-24 Nov) looked like a small gain, but the user's run on data to 30-Nov was worse for gradient boosting, the best model (PR-AUC 0.144 -> 0.141, top 5% precision 14.8% -> 14.2%, 1 of 4 folds better). In v12, removed in v12.1 |
| `block_chatbot.py` | chatbot menu clicks: leave intent, product problem, billing; handovers to an agent | Mixed: logistic regression within-day better on 4/4 folds but PR-AUC 1/4 and top 5% lower; gradient boosting within-day 2/4. Data only from 19-Aug-2026: re-test once September joiners have final labels |

Also tested 02-Dec, not added: **return-flow dynamics** (recent 7/14/30-day counts, spike in the last 7 days, recent depth / latest
step, active days and gap between visits). Script `exp_return_dynamics.py`, results `exp_return_dynamics_results.txt`: none beat the
noise of random features (±0.0005) by the required margin on both models and out-of-time.

To re-add one: paste the file as a new cell in `churn_15d_model` right after the eligibility cell, then add its block name
(`"return attempts"` or `"chatbot"`) to `ALL_BLOCK_NAMES` and `CURRENT_BLOCKS` in the Settings cell.
