# Rental Churn Behaviour — Findings

> **Single-source rebuild (2026-07-22).** Every number, chart, and verify-SQL block below is derived **only** from `furlenco_gold.analytics.rental_churn_query`. No other table is joined — by design.
>
> *Charts: 12 Mermaid `xychart-beta` blocks across §1–§9, with 3 fresh queries (FULL share by month, TTO amount buckets, Care Plan tenure histogram) re-verified on 2026-07-22.*

---

## ⚠️ Read this first — what this table is (and isn't)

`rental_churn_query` is the **churn engine's output**: it contains **only items that have already churned**, via a **return** (`Transaction_type = 'return_item'`) or a **TTO buyout** (`rent_to_purchase_item`). There is **no row for a retained / still-on-rent item**.

Consequences for this document:
- We can describe the **composition and behaviour of churn** (who churns, how, when, how deep, how much revenue leaks) — richly.
- We **cannot** compute a churn *rate*, a survival curve of the active base, or anything needing the non-churned population. Those sections from the previous multi-table version have been **removed** and are listed in [§10](#10-what-this-table-cannot-tell-you).
- Grain is **one row per churned item per billing cycle**. Per-item cuts use `rnk = 1` (latest cycle); depth uses `MAX(rnk)`. Item counts use `COUNT(DISTINCT item_ids)` because an item with an attachment can have >1 `rnk = 1` row.
- Figures span the **table's full history** and are **not** migration- or vertical-filtered beyond what the engine already applies.

---

## Terminology

| Term | Meaning |
|---|---|
| **Churn** | An item leaving the fleet — a **return** or a **TTO buyout**. Both are rows in this table. |
| **FULL churn** (`churn_flag`) | The customer had **no other active items** at churn — a fully lost customer. **Use this for churn counts.** |
| **PARTIAL churn** (`churn_flag`) | The customer still has other active items — one item left, customer stayed. |
| **Return** (`Transaction_type='return_item'`) | Item physically returned. |
| **TTO buyout** (`rent_to_purchase_item`) | "Rent-to-purchase" — customer bought the item out. A *positive* exit (revenue event), not a lost customer. |
| **Billing cycle** (`rnk`) | One monthly revenue-recognition period. `rnk = 1` = latest cycle; `MAX(rnk)` = cycles completed ≈ months on rent. |
| **Days on rent** | `DATEDIFF(pickup_date, activation_date)` — activation to churn. |
| **post_ctd_pickup_days** | Days between the end of the paid billing cycle and actual pickup. **>0 = picked up after the paid period ended → leaked revenue.** |
| **Revenue leakage** | `per_day_revenue × GREATEST(post_ctd_pickup_days, 0)` — rent value of the days an item sat unreturned past its paid-till date. |
| **Care Plan / VAS** (`tenures`) | Furlenco Care add-on months on the item. |

---

## 1. Scale & split

- **834,004 churned items** across **240,323 distinct customers**.
- **Returns dominate: 96.3%** of churn (803,543 items); **TTO buyouts are just 3.7%** (30,461).
- **68.9% is FULL churn** (customer fully lost); 31.1% PARTIAL.
- **~₹43.6 Cr** of monthly revenue was attached to items *at the point they churned* (all-time, a scale indicator — not one month's loss).

| Segment | Items | % | Customers | Avg days on rent | Monthly rev at churn |
|---|---|---|---|---|---|
| Return · FULL | 559,174 | 67.0% | 202,777 | 266 | ₹29.36 Cr |
| Return · PARTIAL | 244,369 | 29.3% | 70,443 | 264 | ₹12.48 Cr |
| TTO · FULL | 15,433 | 1.9% | 8,734 | 454 | ₹0.91 Cr |
| TTO · PARTIAL | 15,028 | 1.8% | 7,877 | 415 | ₹0.81 Cr |

```mermaid
xychart-beta
    title "Churned items by segment (rnk=1)"
    x-axis ["Return·FULL","Return·PARTIAL","TTO·FULL","TTO·PARTIAL"]
    y-axis "Items" 0 --> 600000
    bar [559174, 244369, 15433, 15028]
```

**Takeaway:** churn is overwhelmingly *returns*, and mostly *full* customer loss. TTO is a small, distinct, longer-lived tail (see §5).

<details><summary>🔍 Verify — scale & split (SQL)</summary>

```sql
SELECT Transaction_type, churn_flag,
       COUNT(*) AS items, COUNT(DISTINCT user_id) AS customers,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent,
       ROUND(SUM(total_taxable_amount_value),0)             AS sum_monthly_rev_at_churn
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1
GROUP BY Transaction_type, churn_flag ORDER BY items DESC;
```
</details>

---

## 2. Churn is accelerating 📈

Monthly churned items climbed from **~29K (Mar 2025) to ~47.6K (May 2026)** — roughly **+60% in 14 months** — with FULL-churn share steady near 68%. This is the headline trend in the table.

| Month | Items | Returns | TTO | FULL |
|---|---|---|---|---|
| 2025-03 | 28,967 | 27,987 | 980 | 20,069 |
| 2025-06 | 31,579 | 30,430 | 1,149 | 21,975 |
| 2025-09 | 34,221 | 33,275 | 946 | 23,417 |
| 2025-12 | 37,063 | 35,819 | 1,244 | 25,787 |
| 2026-03 | 39,403 | 37,952 | 1,451 | 27,002 |
| 2026-05 | 47,625 | 46,115 | 1,510 | 32,367 |
| 2026-06 | 45,632 | 44,086 | 1,546 | 31,407 |

*(2026-07 is a partial, in-progress month.)*

```mermaid
xychart-beta
    title "Monthly churned items (rnk=1, by pickup month)"
    x-axis ["Mar25","Jun25","Sep25","Dec25","Mar26","May26","Jun26"]
    y-axis "Items" 0 --> 50000
    bar [28967, 31579, 34221, 37063, 39403, 47625, 45632]
```

And the **FULL-churn share has stayed remarkably flat** in the 67.5–69.6% band across the last 12 months — the rise is in *volume*, not in full-vs-partial mix.

```mermaid
xychart-beta
    title "FULL-churn share by pickup month (%)"
    x-axis ["Jul25","Aug25","Sep25","Oct25","Nov25","Dec25","Jan26","Feb26","Mar26","Apr26","May26","Jun26"]
    y-axis "FULL share (%)" 60 --> 75
    line [68.7, 67.8, 68.4, 67.9, 69.3, 69.6, 68.5, 67.5, 68.5, 68.8, 68.0, 68.9]
```

**Takeaway:** absolute churn volume is growing faster than a flat base would imply — worth pairing with active-base growth (needs another table) to see if the *rate* is rising.

<details><summary>🔍 Verify — monthly trend (SQL)</summary>

```sql
SELECT CAST(DATE_TRUNC('MONTH', pickup_date) AS STRING) AS churn_month,
       COUNT(*) AS items,
       SUM(CASE WHEN Transaction_type='return_item' THEN 1 ELSE 0 END)            AS returns,
       SUM(CASE WHEN Transaction_type='rent_to_purchase_item' THEN 1 ELSE 0 END)  AS tto,
       SUM(CASE WHEN churn_flag='FULL' THEN 1 ELSE 0 END)                         AS full_churn
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND pickup_date >= ADD_MONTHS(CURRENT_DATE, -18)
GROUP BY DATE_TRUNC('MONTH', pickup_date) ORDER BY churn_month;
```
</details>

---

## 3. Billing depth — cycles completed before churn

`MAX(rnk)` per item ≈ months on rent. Only **4.8% churn within 1–2 cycles**; churn concentrates at a **month-3 cliff (22.1%)** and **6–12 cycles (41.7%)**. Once past month 3, items tend to run long (13.3% reach 13+ cycles).

| Billing cycles | Items | % |
|---|---|---|
| 1 | 11,959 | 1.4% |
| 2 | 28,194 | 3.4% |
| 3 | 183,609 | 22.1% |
| 4–5 | 149,501 | 18.0% |
| 6–12 | 347,029 | 41.7% |
| 13+ | 110,926 | 13.3% |

```mermaid
xychart-beta
    title "Churned items by billing cycles completed (MAX rnk)"
    x-axis ["1","2","3","4-5","6-12","13+"]
    y-axis "Items" 0 --> 360000
    bar [11959, 28194, 183609, 149501, 347029, 110926]
```

**Takeaway:** the intervention window is **months 3–6** — retention holds to month 3, then the biggest single drop hits at cycle 3.

<details><summary>🔍 Verify — billing depth (SQL)</summary>

```sql
SELECT CASE WHEN cyc=1 THEN '1' WHEN cyc=2 THEN '2' WHEN cyc=3 THEN '3'
            WHEN cyc<=5 THEN '4-5' WHEN cyc<=12 THEN '6-12' ELSE '13+' END AS billing_cycles,
       MIN(cyc) AS sort_key, COUNT(*) AS items
FROM (SELECT item_ids, MAX(rnk) AS cyc
      FROM furlenco_gold.analytics.rental_churn_query GROUP BY item_ids)
GROUP BY 1 ORDER BY sort_key;
```
</details>

---

## 4. Revenue leakage at pickup — ~₹2.0 Cr 💸

**72% of returns are picked up *within* the paid period** (avg 21 days early — customers give notice before their paid-till date). But **~28% are picked up *after*** the paid period ends, leaking an estimated **~₹2.0 Cr** — almost entirely in the **1–30 day** lag window.

| Pickup lag after paid period | Items | % | Avg lag (days) | Est. leaked revenue |
|---|---|---|---|---|
| Within paid period (≤0) | 579,398 | 72.1% | −21 | ₹0 |
| 1–7 days | 181,004 | 22.5% | 3 | ₹1.02 Cr |
| 8–30 days | 41,844 | 5.2% | 11 | ₹0.84 Cr |
| 31–90 days | 1,147 | 0.1% | 45 | ₹0.11 Cr |
| 90+ days | 150 | 0.0% | 150 | ₹0.04 Cr |

```mermaid
xychart-beta
    title "Returns by pickup-lag bucket (items, rnk=1)"
    x-axis ["≤0d","1-7d","8-30d","31-90d","90+d"]
    y-axis "Items" 0 --> 600000
    bar [579398, 181004, 41844, 1147, 150]
```

And leakage is **accelerating** — from ~₹4.8L/mo (Aug '25) to ~₹14.6L/mo (Jun '26), roughly **3×**:

```mermaid
xychart-beta
    title "Est. monthly leaked revenue (returns picked up after CTD, rupees)"
    x-axis ["Aug25","Oct25","Dec25","Feb26","Apr26","Jun26"]
    y-axis "Rupees" 0 --> 1500000
    bar [475488, 490347, 500204, 804665, 1330550, 1464302]
```

**Takeaway:** tightening pickup SLA in the **1–30 days after CTD** is a direct, quantified recovery lever — the leakage is concentrated there and growing.

> ⚠️ **Caveat carried over from the 2026-07-15 pass (added 2026-07-27).** Every figure in this section derives from `post_ctd_pickup_days` alone. That field disagrees with `charged_till_date_from_item` on **17.7% of rows — 96,581 returns flip their on-time/late verdict** depending on which one you trust (anomaly A1 in [`ANOMALIES.md`](../02_archive/2026-07-15_phase2_behavior/ANOMALIES.md)). Treat the ₹2.0 Cr as an unreconciled upper bound rather than a settled number — see [`RECONCILIATION.md`](../00_start_here/RECONCILIATION.md).

<details><summary>🔍 Verify — leakage buckets & trend (SQL)</summary>

```sql
-- buckets
SELECT CASE WHEN post_ctd_pickup_days<=0 THEN 'within paid'
            WHEN post_ctd_pickup_days<=7 THEN '1-7d'
            WHEN post_ctd_pickup_days<=30 THEN '8-30d'
            WHEN post_ctd_pickup_days<=90 THEN '31-90d' ELSE '90+d' END AS lag,
       COUNT(*) AS items,
       ROUND(SUM(GREATEST(post_ctd_pickup_days,0)*per_day_revenue),0) AS est_leaked_rev
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 AND Transaction_type='return_item' GROUP BY 1;
-- monthly trend
SELECT CAST(revenue_loss_month AS STRING) AS m,
       ROUND(SUM(per_day_revenue*GREATEST(post_ctd_pickup_days,0)),0) AS est_leaked_rev
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 AND Transaction_type='return_item' AND post_ctd_pickup_days>0
  AND revenue_loss_month >= ADD_MONTHS(CURRENT_DATE,-12)
GROUP BY revenue_loss_month ORDER BY m;
```
</details>

---

## 5. TTO buyouts — a distinct, coupon-driven, longer-lived segment

- **30,460 buyouts**, avg **₹5,040** each, **₹15.35 Cr** collected all-time.
- Buyers stay **~14.3 months on rent** before converting (vs ~8.7 mo for returners).
- **89.2% of buyouts used a discount coupon** → conversions are heavily **coupon-driven**, not spontaneous.

```mermaid
xychart-beta
    title "TTO buyouts by amount bucket (items, rnk=1)"
    x-axis ["<2k","2-5k","5-10k","10-20k","20k+"]
    y-axis "Items" 0 --> 12000
    bar [7338, 10463, 9955, 2503, 202]
```

**Takeaway:** TTO is a positive exit and a monetisation lever, but its dependence on coupons means the "spontaneous buyout" rate is low — pricing/coupon design directly drives this line.

<details><summary>🔍 Verify — TTO economics (SQL)</summary>

```sql
SELECT COUNT(*) AS tto_items,
       ROUND(AVG(TTO_amount),0)  AS avg_tto_amount,
       ROUND(SUM(TTO_amount),0)  AS total_tto_amount,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_before_buyout,
       ROUND(100.0*SUM(CASE WHEN discount_coupon IS NOT NULL AND discount_coupon NOT IN ('NA','')
                            THEN 1 ELSE 0 END)/COUNT(*),1) AS pct_with_coupon
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 AND Transaction_type='rent_to_purchase_item';
-- amount-bucket distribution (chart series)
SELECT CASE WHEN TTO_amount<2000  THEN '<2k'
            WHEN TTO_amount<5000  THEN '2-5k'
            WHEN TTO_amount<10000 THEN '5-10k'
            WHEN TTO_amount<20000 THEN '10-20k'
            ELSE '20k+' END AS bucket,
       CAST(COUNT(*) AS BIGINT) AS items
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 AND Transaction_type='rent_to_purchase_item'
GROUP BY 1
ORDER BY MIN(CASE WHEN TTO_amount<2000 THEN 1
                  WHEN TTO_amount<5000 THEN 2
                  WHEN TTO_amount<10000 THEN 3
                  WHEN TTO_amount<20000 THEN 4 ELSE 5 END);
```
</details>

---

## 6. Autopay is not a stickiness signal (among churners)

Autopay is only **21.7%** of churned items, and autopay churners actually leave **sooner** (238 vs 281 days) and closer to their CTD (−9 vs −15 days).

| Autopay | Items | % of churn | Avg days on rent | Avg post-CTD lag |
|---|---|---|---|---|
| false | 653,067 | 78.3% | 281 | −15 |
| true | 180,937 | 21.7% | 238 | −9.3 |

```mermaid
xychart-beta
    title "Churned items by autopay status (rnk=1)"
    x-axis ["Autopay off","Autopay on"]
    y-axis "Items" 0 --> 700000
    bar [653067, 180937]
```

**Caveat:** this is *within churners only* — it says nothing about whether autopay reduces the *probability* of churning (that needs the active base). It only says autopay didn't buy extra tenure among those who did churn.

<details><summary>🔍 Verify — autopay (SQL)</summary>

```sql
SELECT is_autopay_enabled, COUNT(*) AS items,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent,
       ROUND(AVG(CASE WHEN Transaction_type='return_item' THEN post_ctd_pickup_days END),1) AS avg_post_ctd_lag
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 GROUP BY is_autopay_enabled ORDER BY items DESC;
```
</details>

---

## 7. Customer concentration — a heavy tail

The **top 6.3% of customers (10+ churned items)** account for **26% of all churned items**; customers with **5+ items make up ~56%** of churn volume. Meanwhile 31% churned just a single item.

| Churned items / customer | Customers | % customers | Churned items |
|---|---|---|---|
| 1 | 75,012 | 31.2% | 75,012 |
| 2 | 64,975 | 27.0% | 129,950 |
| 3–4 | 46,416 | 19.3% | 159,007 |
| 5–9 | 38,679 | 16.1% | 248,788 |
| 10+ | 15,241 | 6.3% | 218,461 |

```mermaid
xychart-beta
    title "Customers by churned-items-per-customer bucket (rnk=1)"
    x-axis ["1","2","3-4","5-9","10+"]
    y-axis "Customers" 0 --> 80000
    bar [75012, 64975, 46416, 38679, 15241]
```

**Takeaway:** a small set of high-volume accounts (likely B2B / bulk) drives a disproportionate share of churn events — worth a dedicated retention motion.

<details><summary>🔍 Verify — customer concentration (SQL)</summary>

```sql
SELECT CASE WHEN n=1 THEN '1' WHEN n=2 THEN '2' WHEN n<=4 THEN '3-4'
            WHEN n<=9 THEN '5-9' ELSE '10+' END AS items_per_customer,
       MIN(n) AS sort_key, COUNT(*) AS customers, SUM(n) AS churned_items
FROM (SELECT user_id, COUNT(DISTINCT item_ids) AS n
      FROM furlenco_gold.analytics.rental_churn_query WHERE rnk=1 GROUP BY user_id)
GROUP BY 1 ORDER BY sort_key;
```
</details>

---

## 8. Product mix — appliances lead churn

| Item | Churned items | % | Avg days on rent |
|---|---|---|---|
| Refrigerator Single Door 190L | 57,170 | 6.9% | 224 |
| Washing Machine Top Load 6KG | 45,608 | 5.5% | 237 |
| Mattress Premium Foam Queen | 34,260 | 4.1% | 234 |
| Cruxe Mid-Back Office Chair | 32,472 | 3.9% | 234 |
| Mono Mid-Back Office Chair | 25,280 | 3.0% | 188 |
| Blanca Queen Bed | 23,355 | 2.8% | 209 |

```mermaid
xychart-beta
    title "Top 6 items by churned count (rnk=1)"
    x-axis ["Fridge 190L","WM 6kg","Mattress Prem","Cruxe Chair","Mono Chair","Blanca Bed"]
    y-axis "Items" 0 --> 60000
    bar [57170, 45608, 34260, 32472, 25280, 23355]
```

**Takeaway:** appliances (fridge + washing machine = 12.4% of churn) are the single biggest churn category and churn a bit earlier than the fleet average — a natural target for retention/condition programs. *(This is item-name level; a true category rollup needs the product catalog dimension.)*

<details><summary>🔍 Verify — product mix (SQL)</summary>

```sql
SELECT item_name, COUNT(*) AS churned_items,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1 GROUP BY item_name ORDER BY churned_items DESC LIMIT 15;
```
</details>

---

## 9. Care Plan (VAS) attach among churned

**65.9%** of churned items carried a Furlenco Care add-on (avg 2.2 months), with **~₹2.9 Cr** of monthly VAS revenue tied to churn. Attachments are rare (1.2%).

The dominant Care Plan lengths are **1-month** and **3-month** (catalog tier breakpoints); **no plan** is the second-largest group:

```mermaid
xychart-beta
    title "Churned items by Care Plan tenure months (rnk=1)"
    x-axis ["0 (no plan)","1 mo","2 mo","3 mo","4-6 mo","7-12 mo","13+ mo"]
    y-axis "Items" 0 --> 400000
    bar [283667, 392898, 13948, 49800, 71728, 19160, 18]
```

**Caveat:** a high attach rate *among churners* isn't a retention verdict — comparing to the non-churned base (needed for that) requires another table.

<details><summary>🔍 Verify — Care Plan / VAS (SQL)</summary>

```sql
SELECT COUNT(DISTINCT item_ids) AS churned_items,
       ROUND(100.0*COUNT(DISTINCT CASE WHEN tenures>0 THEN item_ids END)/COUNT(DISTINCT item_ids),1) AS pct_with_careplan,
       ROUND(AVG(CASE WHEN tenures>0 THEN tenures END),1) AS avg_careplan_months,
       ROUND(SUM(COALESCE(monthly_item_taxable_vas,0)+COALESCE(monthly_attachment_taxable_vas,0)),0) AS sum_monthly_vas_rev
FROM furlenco_gold.analytics.rental_churn_query WHERE rnk=1;
-- tenure-bucket distribution (chart series)
SELECT CASE WHEN tenures IS NULL OR tenures<=0 THEN '0 (no plan)'
            WHEN tenures=1 THEN '1 mo'
            WHEN tenures=2 THEN '2 mo'
            WHEN tenures=3 THEN '3 mo'
            WHEN tenures<=6 THEN '4-6 mo'
            WHEN tenures<=12 THEN '7-12 mo' ELSE '13+ mo' END AS bucket,
       CAST(COUNT(DISTINCT item_ids) AS BIGINT) AS items
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk=1
GROUP BY 1
ORDER BY MIN(CASE WHEN tenures IS NULL THEN 0 ELSE tenures END);
```
</details>

---

## 10. What this table CANNOT tell you

These cuts existed in the previous multi-table version and were **removed** — `rental_churn_query` has no source for them:

| Removed analysis | Why it can't come from this table | Table it needs |
|---|---|---|
| Churn **rate** / retention % | No retained/active-item rows here (churned-only) | `items` (full active base) |
| Cohort **survival curve** of the active base | Same — no denominator | `items` |
| **Geography** / city cut | No address/city column | `snapshotted_addresses` |
| **Price-band** segmentation of the base | `base_price` here is churned-only | `items` |
| **Win-back** / lapse-and-return | Needs full activation history per customer | `items` |
| **Autopay vs churn probability** | Only churner-side is here (§6 caveat) | `items` |
| **Renewal count** (literal) | Not modeled; `rnk` = billing cycles ≈ months (§3) | `renewals` (under-attributes — see git history) |

> **Correction (2026-07-27).** The price-band row overstates the limitation. The 2026-07-15 pass segmented churned items by price **from this table alone**, using its own `base_price` column with no join ([`sql/05_item_and_price_bands.sql`](../02_archive/2026-07-15_phase2_behavior/sql/05_item_and_price_bands.sql), query B), and found a real signal: sub-₹500 items churn at a median **180 days** vs **243 days** for ₹1,000–1,999. What genuinely needs `items` is price-banding the **active base** (the denominator) — not the churned population. See [`RECONCILIATION.md`](../00_start_here/RECONCILIATION.md).

---

## Recommendations (from this table)

1. **Attack the month-3 cliff (§3).** Retention holds to month 3, then the largest single drop hits — concentrate renewal nudges / plan-extension offers at cycles 2–3.
2. **Close the pickup-SLA leak (§4).** ~₹2.0 Cr leaked and growing 3×; the money is in the **1–30 day** post-CTD window — a reverse-logistics SLA fix converts almost directly to recovered revenue.
3. **Treat appliances as a churn category (§8).** Fridge + washing machine = 12.4% of churn and leave earlier — target condition/service programs.
4. **Design TTO coupons deliberately (§5).** 89% of buyouts are coupon-driven — buyout volume is a pricing lever, not organic.
5. **Stand up a high-volume-account retention motion (§7).** 6.3% of customers drive 26% of churn.

---

## Reusable assets
- **`sql/lens_queries.sql`** — the per-section verify queries above, single-table.
- **`dashboard.html`** — the interactive, single-table version of these findings.
- **`sql/multi_table_model.sql`** — the older multi-table per-subscription model (joins `items` / `swap_items` / `snapshotted_addresses`). Out of this pass's single-table scope, but it is the route to the churn *rate*, survival and geography cuts that §10 lists as unavailable here.
- **[`../00_start_here/RECONCILIATION.md`](../00_start_here/RECONCILIATION.md)** — how these numbers relate to the two earlier passes, and which of their caveats still apply to this one.

*All figures verified live against `furlenco_gold.analytics.rental_churn_query` on 2026-07-22; the 3 charts added in this revision (FULL share by month, TTO amount buckets, Care Plan tenure histogram) were re-verified the same day.*
