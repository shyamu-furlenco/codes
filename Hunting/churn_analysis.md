# Rental Churn — Why Customers Leave

**Window:** 2024-07-01 → 2026-07-01 (24 complete months; the in-progress month is excluded).
**Data as of:** 2026-07-27 12:54 IST (`rental_churn_query.refreshed_at`).
**Sources:** `furlenco_gold.analytics.rental_churn_query` (churn spine) ×
`furlenco_silver.furbooks_evolve.revenue_recognitions` (active base) ×
`furlenco_silver.order_management_systems_evolve.items` / `snapshotted_addresses` (segments).

> **Every number below was re-run live on 2026-07-27.** The SQL that produces each one sits
> in the section that uses it. Where two defensible methods disagree, both are shown rather
> than one being picked silently (see §8).

---

## TL;DR

1. **Churn is not accelerating the way volume suggests.** Churned items rose **+142%**
   (18,784 → 45,550/month) but the active base rose **+150%** (240,969 → 602,480). The
   *rate* was broadly flat.
2. **But it has genuinely deteriorated in the last quarter.** Monthly churn rate fell to a
   **6.79%** trough (Oct'25–Mar'26) then jumped to **7.73%** (Apr–Jun'26) — **+0.94pp, a
   13.8% relative worsening**. May 2026 (8.09%) is the highest month in two years.
3. **Contract term is the dominant driver, by a mile.** Of items activated in a fixed
   12-month cohort, **68.1%** of 1-month plans churned within a year vs **38.6%** of
   12-month plans — a **29.5 percentage-point** spread. Nothing else comes close.
4. **Only 36.1% of items survive 12 months**, and the cliff is **months 2–3** (17.9% of the
   cohort leaves in those two months alone).
5. **Autopay does help** — 60.8% vs 64.9% 12-month churn. Prior analysis concluded the
   opposite because it only looked at customers who had already churned.
6. **Price barely matters** (~4pp across bands) — far weaker than previously implied.

---

## 1. Scale

| | Items | % |
|---|---|---|
| **Total churned** | **744,418** | 100% |
| Returns | 718,141 | 96.5% |
| TTO buyouts | 26,277 | 3.5% |
| FULL churn (customer fully lost) | 511,615 | 68.7% |
| PARTIAL churn (customer retained) | 232,803 | 31.3% |

**217,842** distinct customers churned at least one item; **189,085** were FULL churns.
Total monthly revenue attached to these items at the point they churned: **₹38.8 Cr**
(≈ ₹521/item/month).

| Segment | Items | Customers | Avg days on rent | Monthly rev |
|---|---|---|---|---|
| Return · FULL | 498,336 | 182,230 | 262 | ₹26.09 Cr |
| Return · PARTIAL | 219,805 | 64,284 | 260 | ₹11.22 Cr |
| TTO · FULL | 13,279 | 7,553 | 446 | ₹0.78 Cr |
| TTO · PARTIAL | 12,998 | 6,818 | 410 | ₹0.69 Cr |

*Cross-check: 511,615 + 232,803 = 744,418 ✓ and 718,141 + 26,277 = 744,418 ✓.*

```sql
SELECT COUNT(DISTINCT item_ids) AS total_churned_items,
       COUNT(DISTINCT user_id)  AS total_churned_customers,
       COUNT(DISTINCT CASE WHEN Transaction_type='return_item' THEN item_ids END) AS returns,
       COUNT(DISTINCT CASE WHEN Transaction_type='rent_to_purchase_item' THEN item_ids END) AS tto,
       COUNT(DISTINCT CASE WHEN churn_flag='FULL'    THEN item_ids END) AS full_items,
       COUNT(DISTINCT CASE WHEN churn_flag='PARTIAL' THEN item_ids END) AS partial_items,
       CAST(ROUND(SUM(total_taxable_amount_value)/10000000.0,1) AS DOUBLE) AS mrr_lost_cr
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01';
```

> **Grain rule — this is where past analyses went wrong.** The table holds one row per
> churned item *per billing cycle*. At `rnk = 1` there are **840,943 rows but only 838,160
> distinct items** (0.33% fan-out from attachments). Always use
> `COUNT(DISTINCT item_ids)`, never `COUNT(*)`.

---

## 2. The rate — the number that actually matters

Volume nearly tripled, but so did the base. Measuring churned items against the active
billed base each month tells a different story from the raw counts.

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#2a78d6', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "Monthly churn rate (churned items / active items)"
    x-axis ["Jul24","Aug","Sep","Oct","Nov","Dec","Jan25","Feb","Mar","Apr","May","Jun","Jul25","Aug","Sep","Oct","Nov","Dec","Jan26","Feb","Mar","Apr","May","Jun"]
    y-axis "Churn rate (%)" 6 --> 8.5
    line [7.8, 7.6, 7.1, 7.42, 6.24, 6.68, 7.17, 6.64, 7.68, 7.38, 7.63, 7.29, 7.74, 6.83, 6.9, 6.63, 6.69, 6.91, 6.71, 6.8, 6.97, 7.53, 8.09, 7.56]
```

| Period | Churned items | Blended monthly churn rate |
|---|---|---|
| Jul'24 – Jun'25 | 287,548 | **7.22%** |
| Jul'25 – Sep'25 | 102,054 | 7.15% |
| Oct'25 – Mar'26 | 218,636 | **6.79%** ← best |
| **Apr'26 – Jun'26** | 136,180 | **7.73%** ← worst |

**Read this as:** the business improved retention through late 2025, then gave it all back
and more in the last quarter. At the current base of ~602K items, the 0.94pp deterioration
is roughly **5,700 extra items churning per month**, ≈ **₹29 L/month** of additional
recurring revenue lost.

Raw volume for context — this is the series prior analyses reported as "+142% acceleration":

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#eb6834', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "Churned items per month (volume only — misleading without the base)"
    x-axis ["Jul24","Aug","Sep","Oct","Nov","Dec","Jan25","Feb","Mar","Apr","May","Jun","Jul25","Aug","Sep","Oct","Nov","Dec","Jan26","Feb","Mar","Apr","May","Jun"]
    y-axis "Items" 0 --> 50000
    bar [18784,19263,18889,20722,18755,21745,24881,24073,28801,28889,31306,31440,35121,32761,34172,33282,34615,36964,36750,37681,39344,43142,47488,45550]
```

```sql
WITH churn AS (
  SELECT CAST(DATE_TRUNC('MONTH', pickup_date) AS DATE) AS m,
         COUNT(DISTINCT item_ids) AS churned_items
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE rnk = 1 AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01'
  GROUP BY 1),
base AS (
  SELECT CAST(DATE_TRUNC('MONTH', start_date) AS DATE) AS m,
         COUNT(DISTINCT accountable_entity_id) AS active_items
  FROM furlenco_silver.furbooks_evolve.revenue_recognitions
  WHERE deleted_at IS NULL AND state IN ('PROCESSED','FUTURE')
    AND vertical = 'FURLENCO_RENTAL' AND accountable_entity_type = 'ITEM'
    AND start_date >= '2024-07-01' AND start_date < '2026-07-01'
  GROUP BY 1)
SELECT CAST(c.m AS STRING) AS month, b.active_items, c.churned_items,
       CAST(ROUND(100.0*c.churned_items/b.active_items, 2) AS DOUBLE) AS churn_rate_pct
FROM churn c JOIN base b ON c.m = b.m ORDER BY month;
```

*Active base = distinct ITEM entities with a PROCESSED/FUTURE revenue-recognition cycle
starting that month. This is the denominator no single-table analysis can produce.*

---

## 3. Survival — the month-2/3 cliff

Fixed 12-month cohort (items activated 2024-07-01 → 2025-06-30, non-migrated, `FURLENCO_RENTAL`),
tracked for a full year so every item has equal observation time.

**Only 36.1% of the cohort survives 12 months.** The single steepest drop is **months 2–3**
combined (17.9% of the whole cohort leaves in those two months alone).

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#2a78d6', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "Survival curve — % of cohort still active, by month since activation"
    x-axis ["M0","M1","M2","M3","M4","M5","M6","M7","M8","M9","M10","M11"]
    y-axis "Surviving (%)" 30 --> 100
    line [98.44, 95.20, 85.88, 77.26, 70.57, 63.30, 56.14, 51.81, 48.12, 44.23, 40.51, 36.09]
```

| Month since activation | Items churned | % of cohort | Cumulative churn | Surviving |
|---|---|---|---|---|
| 0 | 7,427 | 1.56% | 1.56% | 98.44% |
| 1 | 15,436 | 3.24% | 4.80% | 95.20% |
| **2** | **44,379** | **9.32%** | 14.12% | 85.88% |
| **3** | **41,021** | **8.61%** | 22.74% | 77.26% |
| 4 | 31,874 | 6.69% | 29.43% | 70.57% |
| 5 | 34,632 | 7.27% | 36.70% | 63.30% |
| 6 | 34,061 | 7.15% | 43.86% | 56.14% |
| 7 | 20,620 | 4.33% | 48.19% | 51.81% |
| 8 | 17,574 | 3.69% | 51.88% | 48.12% |
| 9 | 18,521 | 3.89% | 55.77% | 44.23% |
| 10 | 17,730 | 3.72% | 59.49% | 40.51% |
| 11 | 21,033 | 4.42% | 63.91% | 36.09% |

Cohort size: 476,170 items.

```sql
WITH cohort AS (
  SELECT i.id, CAST(i.activation_date AS DATE) AS act
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.is_migrated_for_evolve <> 'true'
    AND i.activation_date >= '2024-07-01' AND i.activation_date < '2025-07-01'
),
ch AS (
  SELECT item_ids AS id, MIN(CAST(pickup_date AS DATE)) AS pickup
  FROM furlenco_gold.analytics.rental_churn_query WHERE rnk = 1 GROUP BY item_ids
),
j AS (
  SELECT CASE WHEN ch.pickup IS NULL THEN NULL ELSE DATEDIFF(ch.pickup, c.act) END AS days
  FROM cohort c LEFT JOIN ch ON c.id = ch.id
),
tot AS (SELECT COUNT(*) AS n FROM j),
b AS (
  SELECT LEAST(CAST(FLOOR(days/30.44) AS INT), 12) AS month_k, COUNT(*) AS churned
  FROM j WHERE days IS NOT NULL AND days <= 365 GROUP BY 1
)
SELECT b.month_k, b.churned,
       CAST(ROUND(100.0*b.churned/tot.n, 2) AS DOUBLE) AS pct_of_cohort,
       CAST(ROUND(100.0*SUM(b.churned) OVER (ORDER BY b.month_k)/tot.n, 2) AS DOUBLE) AS cumulative_churn_pct
FROM b CROSS JOIN tot ORDER BY b.month_k;
```

**Takeaway:** the intervention window is **months 2–3**, not month-12 (the renewal boundary
for a 12-month plan). Retention holds through month 1, then breaks hard before most
customers ever reach a formal renewal decision — this looks like an early-dissatisfaction
signal, not a contract-boundary effect.

---

## 4. What actually predicts churn

Same fixed 12-month cohort as §3, so every segment is compared on equal observation time —
this is the comparison no earlier pass in this investigation could make, because it requires
the active-base join.

### 4a. Plan tenure — by far the strongest driver (29.5pp spread)

| Plan term | Cohort items | Churned within 12mo | Churn rate |
|---|---|---|---|
| 1 month | 341,768 | 232,849 | **68.1%** |
| 3 months | 42,552 | 19,428 | 45.7% |
| 6 months | 66,031 | 42,081 | 63.7% |
| 12 months | 25,806 | 9,950 | **38.6%** |

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#1baf7a', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "12-month churn rate by plan term"
    x-axis ["1-month","3-month","6-month","12-month"]
    y-axis "Churn rate (%)" 0 --> 80
    bar [68.1, 45.7, 63.7, 38.6]
```

**1-month plans churn at nearly double the rate of 12-month plans.** The 6-month tier is a
genuine anomaly — it churns *worse* than 3-month (63.7% vs 45.7%) despite the longer
commitment, which earlier phase-2 work also flagged as unexplained ("3-month plans
out-retain 6-month"). Confirmed here on a full-year, equal-observation-time basis.

### 4b. Autopay — protective, not neutral (contradicts a prior finding)

| Autopay | Cohort items | Churned within 12mo | Churn rate |
|---|---|---|---|
| Off | 360,877 | 234,229 | 64.9% |
| **On** | 115,293 | 70,079 | **60.8%** |

A **4.1pp** gap in autopay's favor. The earlier finding that "autopay churners leave sooner"
was measured *among churners only* — it could never show autopay's protective effect
because it excluded everyone autopay was keeping active. Measured correctly (churned vs.
still-active), autopay reduces the odds of leaving.

### 4c. Geography — a real but secondary signal (13.7pp spread)

| City | Cohort items | Churn rate |
|---|---|---|
| Kolkata | 3,967 | **55.9%** ← best |
| Mumbai | 83,109 | 60.7% |
| Bengaluru | 147,609 | 62.1% |
| Pune | 41,118 | 63.7% |
| Gurugram | 36,087 | 64.3% |
| Noida | 29,746 | 66.0% |
| Delhi | 42,630 | 66.7% |
| Chennai | 15,471 | 67.0% |
| Hyderabad | 47,891 | 67.5% |
| Faridabad | 3,022 | 68.3% |
| Chandigarh | 3,470 | 68.3% |
| Ghaziabad | 5,391 | 68.4% |
| Jaipur | 6,565 | **69.6%** ← worst |

(Cities with <3,000 cohort items excluded for stability.)

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#4a3aa7', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "12-month churn rate by city (top and bottom 4 of 13 shown)"
    x-axis ["Kolkata","Mumbai","Bengaluru","Pune","Delhi","Hyderabad","Chandigarh","Jaipur"]
    y-axis "Churn rate (%)" 50 --> 72
    bar [55.9, 60.7, 62.1, 63.7, 66.7, 67.5, 68.3, 69.6]
```

### 4d. Price — weak, contrary to earlier framing

| Base price band | Cohort items | Churn rate |
|---|---|---|
| <₹500 | 261,030 | 64.8% |
| ₹500–999 | 180,512 | 63.2% |
| ₹1,000–1,999 | 30,353 | 60.9% |
| ₹2,000–4,999 | 4,257 | 61.1% |
| ₹5,000+ | 18 | 77.8% *(n too small — ignore)* |

Excluding the negligible ₹5,000+ bucket, the spread across 99.99% of the cohort is only
**~4 percentage points** — an order of magnitude weaker than plan term (§4a). A prior pass's
description of price as a meaningful churn driver ("cheap churns ~2 months faster") measured
*days-to-churn among churners*, which is a different and much noisier comparison than
*probability of churning* on a controlled cohort. On this measure, price is a minor factor.

```sql
WITH cohort AS (
  SELECT i.id,
         TRY_CAST(CAST(i.current_pricing_details_baseprice AS STRING) AS DOUBLE) AS bp,
         i.tenure_in_months   AS term,
         i.is_autopay_enabled AS autopay,
         CAST(i.activation_date AS DATE) AS act
  FROM furlenco_silver.order_management_systems_evolve.items i
  WHERE i.vertical = 'FURLENCO_RENTAL' AND i.is_migrated_for_evolve <> 'true'
    AND i.activation_date >= '2024-07-01' AND i.activation_date < '2025-07-01'
),
ch AS (
  SELECT item_ids AS id, MIN(CAST(pickup_date AS DATE)) AS pickup
  FROM furlenco_gold.analytics.rental_churn_query WHERE rnk = 1 GROUP BY item_ids
),
j AS (
  SELECT c.bp, c.term, c.autopay,
         CASE WHEN ch.pickup IS NOT NULL AND DATEDIFF(ch.pickup, c.act) <= 365 THEN 1 ELSE 0 END AS churned_12m
  FROM cohort c LEFT JOIN ch ON c.id = ch.id
)
-- price band
SELECT CASE WHEN bp <  500 THEN '<500' WHEN bp < 1000 THEN '500-999'
            WHEN bp < 2000 THEN '1000-1999' WHEN bp < 5000 THEN '2000-4999'
            ELSE '5000+' END AS bucket,
       COUNT(*) AS cohort_items,
       CAST(ROUND(100.0*SUM(churned_12m)/COUNT(*),1) AS DOUBLE) AS churn_12m_pct
FROM j GROUP BY 1;
-- plan term: same pattern, GROUP BY term
-- autopay:   same pattern, GROUP BY autopay
```

For city, join `snapshotted_addresses` on `items.snapshotted_delivery_address_id` and
`GROUP BY city HAVING COUNT(*) >= 3000`.

---

## 5. Revenue leakage at pickup — two numbers, ₹1.71 Cr and ₹15.08 Cr, unreconciled

`rental_churn_query` carries two fields that both claim to measure "picked up after the paid
period ended," and **they disagree on 96,581 of 718,141 returns (13.4%)**.

| Method | Field | Late returns | Leaked revenue |
|---|---|---|---|
| A | `post_ctd_pickup_days > 0` | 197,234 (27.5%) | **₹1.71 Cr** |
| B | `pickup_date` vs `charged_till_date_from_item` | 293,321 (40.8%) | **₹15.08 Cr** |

That is an **8.8× difference in estimated leakage** depending purely on which field is
trusted, on identical underlying pickups. The column comments (pulled live from the catalog)
explain why they can diverge: `post_ctd_pickup_days` is precomputed inside the pipeline
against a billing-cycle boundary, while `charged_till_date_from_item` is `items.charged_till_date`
— the live billing watermark, which can move independently after the cycle that produced
`post_ctd_pickup_days` was computed. **Neither field is officially documented as
authoritative for this purpose**, and I could not resolve the discrepancy from data alone —
it needs an owner of the billing pipeline to confirm which watermark reflects the true
paid-through date at pickup time.

**Do not quote either number as settled.** Report the range (₹1.71–15.08 Cr) with this
caveat attached, or escalate to Furbooks/SMS engineering to determine the authoritative
field before using this for a revenue-impact decision.

```sql
SELECT
  COUNT(DISTINCT item_ids) AS returns_total,
  COUNT(DISTINCT CASE WHEN post_ctd_pickup_days > 0 THEN item_ids END) AS late_by_postctd,
  COUNT(DISTINCT CASE WHEN DATEDIFF(CAST(pickup_date AS DATE), charged_till_date_from_item) > 0
                      THEN item_ids END) AS late_by_ctd_field,
  COUNT(DISTINCT CASE WHEN (post_ctd_pickup_days > 0)
                        <> (DATEDIFF(CAST(pickup_date AS DATE), charged_till_date_from_item) > 0)
                      THEN item_ids END) AS verdict_disagrees,
  CAST(ROUND(SUM(CASE WHEN post_ctd_pickup_days > 0
                      THEN post_ctd_pickup_days * per_day_revenue ELSE 0 END)/10000000.0, 2) AS DOUBLE) AS leaked_cr_postctd,
  CAST(ROUND(SUM(CASE WHEN DATEDIFF(CAST(pickup_date AS DATE), charged_till_date_from_item) > 0
                      THEN DATEDIFF(CAST(pickup_date AS DATE), charged_till_date_from_item) * per_day_revenue
                      ELSE 0 END)/10000000.0, 2) AS DOUBLE) AS leaked_cr_ctd_field
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND Transaction_type = 'return_item'
  AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01';
```

---

## 6. TTO buyouts — a small, coupon-driven, positive exit

**26,277 buyouts** (3.5% of churn) — a positive exit, not a lost customer.

| Metric | Value |
|---|---|
| Avg buyout amount | ₹5,075 |
| Total collected | **₹13.36 Cr** |
| Avg days before buyout | 428 (vs ~250 for returns) |
| % using a discount coupon | **89.9%** |

**Takeaway:** buyout volume is a pricing/coupon lever, not organic — 9 in 10 conversions
are coupon-assisted. `discount_coupon` is only ever populated for TTO rows (confirmed from
the column comment), so this is not comparable to returns.

```sql
SELECT COUNT(DISTINCT item_ids) AS tto_items,
       CAST(ROUND(AVG(TTO_amount),0) AS DOUBLE) AS avg_tto_amount,
       CAST(ROUND(SUM(TTO_amount)/10000000.0, 2) AS DOUBLE) AS total_tto_cr,
       CAST(ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS DOUBLE) AS avg_days_before_buyout,
       CAST(ROUND(100.0*COUNT(DISTINCT CASE WHEN discount_coupon IS NOT NULL
                                             AND discount_coupon NOT IN ('NA','') THEN item_ids END)
                  /COUNT(DISTINCT item_ids),1) AS DOUBLE) AS pct_with_coupon
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND Transaction_type = 'rent_to_purchase_item'
  AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01';
```

---

## 7. Product mix and customer concentration

### Top products by churned volume

| Item | Churned items | Avg days on rent | MRR lost | % churn ≤90d |
|---|---|---|---|---|
| Refrigerator Single Door 190L | 52,227 | 226 | ₹3.35 Cr | 16.2% |
| Washing Machine Top Load 6KG | 41,572 | 239 | ₹3.04 Cr | 14.8% |
| Mattress Premium Foam Queen | 29,039 | 242 | ₹1.36 Cr | 19.0% |
| Cruxe Mid-Back Office Chair | 29,030 | 239 | ₹0.74 Cr | 14.7% |
| Mono Mid-Back Office Chair | 23,763 | 186 | ₹0.44 Cr | 20.4% |
| Blanca Queen Bed | 21,071 | 211 | ₹0.96 Cr | 19.1% |

Fridge + washing machine alone = **12.6%** of all churned items and **₹6.39 Cr** (16.5%) of
MRR lost — the single biggest product-level concentration in the data.

### Customer concentration — a heavy tail

| Churned items / customer | Customers | % of customers | Churned items | % of items |
|---|---|---|---|---|
| 1 | 69,014 | 31.7% | 69,014 | 9.3% |
| 2 | 59,023 | 27.1% | 118,046 | 15.9% |
| 3–4 | 41,783 | 19.2% | 143,081 | 19.2% |
| 5–9 | 34,604 | 15.9% | 222,355 | 29.9% |
| **10+** | **13,418** | **6.2%** | **191,922** | **25.8%** |

```mermaid
%%{init: {'themeVariables': {'xyChart': {'backgroundColor': '#fcfcfb', 'plotColorPalette': '#e87ba4', 'titleColor': '#0b0b0b', 'xAxisLabelColor': '#52514e', 'xAxisTitleColor': '#0b0b0b', 'xAxisLineColor': '#c3c2b7', 'xAxisTickColor': '#c3c2b7', 'yAxisLabelColor': '#52514e', 'yAxisTitleColor': '#0b0b0b', 'yAxisLineColor': '#c3c2b7', 'yAxisTickColor': '#c3c2b7'}}}}%%
xychart-beta
    title "Share of churned items by customer's churn-volume bucket"
    x-axis ["1 item","2 items","3-4 items","5-9 items","10+ items"]
    y-axis "% of churned items" 0 --> 32
    bar [9.3, 15.9, 19.2, 29.9, 25.8]
```

**6.2% of customers (10+ churned items each) account for 25.8% of all churned items** —
almost certainly bulk/B2B accounts, and a distinct retention motion from the single-item
consumer majority (31.7% of customers, only one item each).

```sql
SELECT item_name, COUNT(DISTINCT item_ids) AS churned_items,
       CAST(ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS DOUBLE) AS avg_days_on_rent,
       CAST(ROUND(SUM(total_taxable_amount_value)/10000000.0,2) AS DOUBLE) AS mrr_lost_cr
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01'
GROUP BY item_name ORDER BY churned_items DESC LIMIT 15;

WITH per_user AS (
  SELECT user_id, COUNT(DISTINCT item_ids) AS n
  FROM furlenco_gold.analytics.rental_churn_query
  WHERE rnk = 1 AND pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01'
  GROUP BY user_id)
SELECT CASE WHEN n=1 THEN '1' WHEN n=2 THEN '2' WHEN n<=4 THEN '3-4'
            WHEN n<=9 THEN '5-9' ELSE '10+' END AS bucket,
       COUNT(*) AS customers, SUM(n) AS churned_items
FROM per_user GROUP BY 1;
```

---

## 8. Data-quality notes and what this file corrects

- **Fan-out:** `rnk = 1` gives 840,943 rows but 838,160 distinct items (0.33%). Always
  `COUNT(DISTINCT item_ids)`.
- **`Transaction_type_detail` is not `churn_flag`.** The column comment confirms these are
  two independently-computed FULL/PARTIAL flags that can disagree — this file uses
  `churn_flag` throughout, per the column's own documentation.
- **`charge_till_date` and `updated_at` are pipeline run-timestamps, not business dates** —
  confirmed from column comments. Never use them for date logic; use
  `charged_till_date_from_item` and `revenue_loss_month` instead.
- **Migrated items contaminate long-tenure figures.** Pre-migration items
  (`is_migrated_for_evolve = 'true'`) carry unreliable activation history; excluded from
  every cohort query in this file (441,339 of 6.1M raw rows, ~7%, all-time).
- **Corrected from earlier analysis in this investigation:**
  - Churn "accelerating +142%" — mostly base growth (+150%); the real signal is the
    **recent rate deterioration** (§2), which earlier work never surfaced.
  - "Autopay doesn't help" — reversed; it measured churners only (§4b).
  - "Price is a meaningful driver" — much weaker than framed once measured as a churn
    *rate* rather than *tenure among churners* (§4d).
  - The ₹2.0 Cr leakage estimate — now shown as an unresolved range, ₹1.71–15.08 Cr (§5).
- **Reproducibility:** every figure has its exact SQL inline. Re-run against
  `furlenco_gold.analytics.rental_churn_query` / `furlenco_silver.furbooks_evolve.revenue_recognitions`
  / `furlenco_silver.order_management_systems_evolve.items` + `snapshotted_addresses`
  to refresh.
