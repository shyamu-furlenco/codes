-- =====================================================================================
-- Rental Churn Behaviour — Lens Queries  (SINGLE SOURCE: rental_churn_query only)
-- Source : furlenco_gold.analytics.rental_churn_query  (churn engine output)
-- Scope  : CHURNED items only (returns + TTO buyouts). No other table is joined — by design.
-- Grain  : one row per churned item per billing cycle. rnk=1 = latest cycle; MAX(rnk) = depth.
--          Item counts use COUNT(DISTINCT item_ids) (attachments can add >1 rnk=1 row).
-- NOTE   : this table has NO retained/active-item rows -> no churn RATE / survival of active base
--          / geography / price-band possible here (see findings §10). Verified live 2026-07-22.
-- Catalog: furlenco_gold (NOT 'gold').
-- =====================================================================================

-- ---------- 1. SCALE & SPLIT (returns vs TTO, FULL vs PARTIAL) ----------
SELECT Transaction_type, churn_flag,
       COUNT(*)                 AS items,
       COUNT(DISTINCT user_id)  AS customers,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent,
       ROUND(SUM(total_taxable_amount_value),0)             AS sum_monthly_rev_at_churn
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1
GROUP BY Transaction_type, churn_flag ORDER BY items DESC;

-- ---------- 2. CHURN TREND (monthly, by pickup month) — accelerating ----------
SELECT CAST(DATE_TRUNC('MONTH', pickup_date) AS STRING) AS churn_month,
       COUNT(*) AS items,
       SUM(CASE WHEN Transaction_type='return_item' THEN 1 ELSE 0 END)            AS returns,
       SUM(CASE WHEN Transaction_type='rent_to_purchase_item' THEN 1 ELSE 0 END)  AS tto,
       SUM(CASE WHEN churn_flag='FULL' THEN 1 ELSE 0 END)                         AS full_churn
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND pickup_date >= ADD_MONTHS(CURRENT_DATE, -18)
GROUP BY DATE_TRUNC('MONTH', pickup_date) ORDER BY churn_month;

-- ---------- 3. BILLING DEPTH (cycles completed before churn = MAX(rnk)) ----------
-- rnk = monthly revenue-recognition cycles ≈ months on rent. Month-3 cliff.
SELECT CASE WHEN cyc=1 THEN '1' WHEN cyc=2 THEN '2' WHEN cyc=3 THEN '3'
            WHEN cyc<=5 THEN '4-5' WHEN cyc<=12 THEN '6-12' ELSE '13+' END AS billing_cycles,
       MIN(cyc) AS sort_key, COUNT(*) AS items
FROM (SELECT item_ids, MAX(rnk) AS cyc
      FROM furlenco_gold.analytics.rental_churn_query GROUP BY item_ids)
GROUP BY 1 ORDER BY sort_key;

-- ---------- 4a. REVENUE LEAKAGE — pickup lag after paid period (returns) ----------
-- post_ctd_pickup_days > 0  => item sat unreturned past its paid-till date -> leaked rent.
SELECT CASE WHEN post_ctd_pickup_days<=0 THEN 'a. within paid (<=0)'
            WHEN post_ctd_pickup_days<=7 THEN 'b. 1-7 days'
            WHEN post_ctd_pickup_days<=30 THEN 'c. 8-30 days'
            WHEN post_ctd_pickup_days<=90 THEN 'd. 31-90 days' ELSE 'e. 90+ days' END AS pickup_lag,
       COUNT(*) AS items,
       ROUND(AVG(post_ctd_pickup_days),0) AS avg_lag_days,
       ROUND(SUM(GREATEST(post_ctd_pickup_days,0)*per_day_revenue),0) AS est_leaked_rev
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND Transaction_type = 'return_item'
GROUP BY 1 ORDER BY 1;

-- ---------- 4b. REVENUE LEAKAGE — monthly trend (accelerating ~3x) ----------
SELECT CAST(revenue_loss_month AS STRING) AS loss_month,
       COUNT(DISTINCT item_ids) AS items_leaking,
       ROUND(SUM(per_day_revenue * GREATEST(post_ctd_pickup_days,0)),0) AS est_leaked_rev
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND Transaction_type='return_item' AND post_ctd_pickup_days > 0
  AND revenue_loss_month >= ADD_MONTHS(CURRENT_DATE, -12)
GROUP BY revenue_loss_month ORDER BY loss_month;

-- ---------- 5. TTO ECONOMICS (buyouts — coupon-driven, longer-lived) ----------
SELECT COUNT(*) AS tto_items,
       ROUND(AVG(TTO_amount),0)  AS avg_tto_amount,
       ROUND(SUM(TTO_amount),0)  AS total_tto_amount,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_before_buyout,
       ROUND(100.0*SUM(CASE WHEN discount_coupon IS NOT NULL AND discount_coupon NOT IN ('NA','')
                            THEN 1 ELSE 0 END)/COUNT(*),1) AS pct_with_coupon
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 AND Transaction_type = 'rent_to_purchase_item';

-- ---------- 6. AUTOPAY (among churners — NOT a stickiness signal) ----------
SELECT is_autopay_enabled, COUNT(*) AS items,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent,
       ROUND(AVG(CASE WHEN Transaction_type='return_item' THEN post_ctd_pickup_days END),1) AS avg_post_ctd_lag
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 GROUP BY is_autopay_enabled ORDER BY items DESC;

-- ---------- 7. CUSTOMER CONCENTRATION (heavy tail) ----------
SELECT CASE WHEN n=1 THEN '1' WHEN n=2 THEN '2' WHEN n<=4 THEN '3-4'
            WHEN n<=9 THEN '5-9' ELSE '10+' END AS items_per_customer,
       MIN(n) AS sort_key, COUNT(*) AS customers, SUM(n) AS churned_items
FROM (SELECT user_id, COUNT(DISTINCT item_ids) AS n
      FROM furlenco_gold.analytics.rental_churn_query WHERE rnk = 1 GROUP BY user_id)
GROUP BY 1 ORDER BY sort_key;

-- ---------- 8. PRODUCT MIX (item-name level; appliances lead) ----------
SELECT item_name, COUNT(*) AS churned_items,
       ROUND(AVG(DATEDIFF(pickup_date, activation_date)),0) AS avg_days_on_rent
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1 GROUP BY item_name ORDER BY churned_items DESC LIMIT 15;

-- ---------- 9. CARE PLAN / VAS attach among churned ----------
SELECT COUNT(DISTINCT item_ids) AS churned_items,
       ROUND(100.0*COUNT(DISTINCT CASE WHEN tenures>0 THEN item_ids END)/COUNT(DISTINCT item_ids),1) AS pct_with_careplan,
       ROUND(AVG(CASE WHEN tenures>0 THEN tenures END),1) AS avg_careplan_months,
       ROUND(SUM(COALESCE(monthly_item_taxable_vas,0)+COALESCE(monthly_attachment_taxable_vas,0)),0) AS sum_monthly_vas_rev
FROM furlenco_gold.analytics.rental_churn_query
WHERE rnk = 1;
