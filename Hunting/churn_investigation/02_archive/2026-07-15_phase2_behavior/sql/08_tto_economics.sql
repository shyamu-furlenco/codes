-- Exploratory: TTO buyout economics by tenure at buyout — buyout price, price as a
-- multiple of the item's monthly rent, coupon usage, FULL share. TTO rows only.
WITH base AS (
  SELECT * FROM furlenco_gold.analytics.rental_churn_query
  WHERE pickup_date >= '2024-07-01' AND pickup_date < '2026-07-01' AND rnk = 1
    AND Transaction_type = 'rent_to_purchase_item'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY item_ids ORDER BY start_date DESC, recognised_at DESC) = 1
),
d AS (
  SELECT TTO_amount, total_taxable_amount_value, discount_coupon, churn_flag,
         DATEDIFF(CAST(pickup_date AS DATE), CAST(activation_date AS DATE)) AS tenure_days
  FROM base
)
SELECT
  CASE WHEN d.tenure_days <= 180 THEN '0-180d'
       WHEN d.tenure_days <= 365 THEN '181-365d'
       WHEN d.tenure_days <= 730 THEN '366-730d'
       ELSE '730d+' END AS tenure_bucket,
  COUNT(*) AS items,
  COUNT(CASE WHEN d.TTO_amount IS NULL THEN 1 END) AS null_tto_amount,
  ROUND(MEDIAN(d.TTO_amount), 0) AS median_tto_amount,
  ROUND(AVG(d.TTO_amount), 0) AS avg_tto_amount,
  ROUND(MEDIAN(d.TTO_amount / NULLIF(d.total_taxable_amount_value, 0)), 1) AS median_tto_to_monthly_rent_ratio,
  ROUND(AVG(CASE WHEN d.discount_coupon IS NOT NULL AND TRIM(d.discount_coupon) <> '' THEN 1.0 ELSE 0.0 END), 4) AS coupon_share,
  ROUND(AVG(CASE WHEN d.churn_flag = 'FULL' THEN 1.0 ELSE 0.0 END), 4) AS full_share
FROM d
GROUP BY tenure_bucket
ORDER BY tenure_bucket;
