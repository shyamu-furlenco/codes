# Early Churn Model: Rental Customers

## Problem statement

We want to predict which **newly acquired rental customers will fully churn within 3 months (90 days) of joining**,
so that retention can step in before they leave.

| Term | Definition |
|---|---|
| **New customer (acquisition)** | A customer whose first non-cancelled `FURLENCO_RENTAL` item was delivered or activated in the acquisition month (`least(min(delivery_date), min(activation_date))` on `order_management_systems_evolve.items`). Customers who rented before are not new. |
| **Joining day (day 0)** | The acquisition date above (IST). |
| **Churn (target = 1)** | The customer has **no product left** on rent after a return request. Source: `furlenco_gold.analytics.rental_churn_query` with `churn_flag = 'FULL'`, `rnk = 1` (last cycle), `Transaction_type = 'return_item'`, `vertical = 'FURLENCO_RENTAL'`. A customer is churned if this FULL pickup falls on **days 0–90** after joining. |
| **Not churned (target = 0)** | Everyone else, including customers who returned only some items (partial returns). |
| **Decision day** | For a churner, the day they placed the return request behind the FULL pickup (`returns.created_at`, joined via `transaction_id = returns.id`). The pickup follows a median of about 4 days later. |
| **M1 / M2 / M3** | Days 0–30 / 31–60 / 61–90 after joining. |

The work is in the Databricks folder `churn modeling`. This README covers the features chosen in
`Moengage feature selections`, which is built on the August-2026 new-customer cohort.

## Features identified (MoEngage in-app return journey)

The strongest signal is whether, and how much, a customer visits the **in-app return journey** before deciding
to leave. There are 18 MoEngage events (`furlenco_silver.moengage.moengage_events`, joined to our `user_id` through
`moengage_users`), grouped into 4 steps:

| Step | MoEngage events |
|---|---|
| **Opened return screen** | Return Products Screen Opened, Return Products Proceed Clicked, Return Reason Selected, Returns PSMT Pop Up Displayed, Returns PSMT Pop Up Clicked |
| **Saw retention offer** | Retention Pitch Loaded, Retention Pitch Widgets Loaded, Returns Scratch Card Scratched, TTO Pitch Loaded, Returns Scratch Card CTA Returns Products Clicked, TTO Pitch Screen Return Item CTA clicked, Returns Scratch Card CTA Apply offer Clicked |
| **Placed a return** (an earlier one, not the churning one) | Return Slot Selected, Return Success Page Opened, Return Settlements Page Opened |
| **Cancelled a return** | Proceed to Cancel Return Tapped, Return Cancellation Enrichment Page Opened, Return Cancellation Reason Selection Screen Opened |

### Candidate features, per customer and per month (M1, M2, M3)

| Feature | Definition |
|---|---|
| `did_return_event_m{1,2,3}` | Flag: at least one return-journey event in the month |
| `return_events_m{1,2,3}` | Count of return-journey events in the month. One visit logs several events. |
| `return_event_bucket_m{1,2,3}` | Count bucketed as 0 / 1–2 / 3–5 / 6–10 / 11+ |
| `step_<step>_m{1,2,3}` | Flag per step: opened return screen, saw retention offer, placed an earlier return, cancelled a return |
| `first_return_visit_month` | Month of the first return-journey visit: none / M1 / M2 / M3 |
| `days_since_first_return_visit`, `days_since_last_return_visit` | Recency of the return visits relative to the scoring day (the notebook measures this as "signal time" before the decision) |
| Consecutive activity (to explore) | Return events in M1 **and** M2, then churn in M3 |

### Leakage rules (must hold when building features)

- For a churner, **only events before the decision day count**. Visits made while placing the churning return are the
  churn itself, not a warning sign. Earlier visits, and earlier requests that were placed and then cancelled, do count.
- A month only measures customers who are still undecided when it starts. A churner who decided on day 20 is
  measured in M1 only.
- Only customers with a MoEngage id can have these features.
- At scoring time, use only events up to the scoring day, never events from later in the 90-day window.

### Next ideas listed in the notebook

1. Add the MoEngage **Service_request bot** events as a family of features.
2. Build timelines after the first return event, group customers by them, and plot other features to find combined
   patterns.
