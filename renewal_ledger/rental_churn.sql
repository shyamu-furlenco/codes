
--create materialized view mv_churn_query as 


WITH
  base AS (
    SELECT
      items.id AS item_id,
      activation_date,
      return_items.state as return_item_state,
      user_id,
      CASE
        WHEN return_items.created_at IS NULL
        AND rent_to_purchase_orders.created_at IS NULL THEN NULL
        WHEN rent_to_purchase_orders.created_at IS NULL THEN return_id
        WHEN return_items.created_at IS NULL THEN rent_to_purchase_order_id
      END AS Transaction_id,
      CASE
        WHEN return_items.created_at IS NULL
        AND rent_to_purchase_orders.created_at IS NULL THEN CURRENT_DATE + 1
        WHEN rent_to_purchase_orders.created_at IS NULL THEN return_items.created_at + interval '330 minutes'
        WHEN return_items.created_at IS NULL THEN rent_to_purchase_orders.created_at + interval '330 minutes'
      END AS item_transaction_date,
      NULLIF(
        json_extract_path_text(
          rent_to_purchase_items.payment_details,
          'payableAfterPaymentOffers',
          'byCashPreTax'
        ),
        ''
      ) AS tto_pay,
      NULLIF(
        json_extract_path_text(
          json_extract_array_element_text(rent_to_purchase_items.offers_snapshot, 1),
          'code'
        ),
        ''
      ) AS code_2,
      NULLIF(
        json_extract_path_text(
          json_extract_array_element_text(rent_to_purchase_items.offers_snapshot, 1),
          'discountAmount'
        ),
        ''
      )::float AS code_2_discount,
      CASE
        WHEN return_items.created_at IS NULL
        AND rent_to_purchase_orders.created_at IS NULL THEN NULL
        WHEN rent_to_purchase_orders.created_at IS NULL THEN 'return_item'
        WHEN return_items.created_at IS NULL THEN 'rent_to_purchase_item'
      END AS Transaction_type,
      return_items.updated_at + interval '330 minutes' as return_item_updated_at
    FROM
      order_management_systems_evolve.items
      LEFT JOIN order_management_systems_evolve.return_items ON items.id = return_items.item_id
      AND return_items.state != 'CANCELLED'
      LEFT JOIN order_management_systems_evolve.rent_to_purchase_items ON rent_to_purchase_items.item_id = items.id
      AND POSITION(
        'paid' IN LOWER(rent_to_purchase_items.payment_details)
      ) > 0
      LEFT JOIN order_management_systems_evolve.rent_to_purchase_orders ON rent_to_purchase_orders.id = rent_to_purchase_items.rent_to_purchase_order_id
    WHERE
      items.vertical = 'FURLENCO_RENTAL'
      AND items.state != 'CANCELLED'
  ),
  
  
  
  
  base1 AS (
    SELECT
      base.item_id AS base_item_id,
      base.activation_date AS base_activation_date,
      base.user_id AS base_user_id,
      base.Transaction_id AS base_transaction_id,
      base.item_transaction_date AS base_item_transaction_date,
      base.Transaction_type AS base_transaction_type,
      dummy.*
      -- base.Transaction_id, base.item_transaction_date, sum(case when dummy.activation_date < dummy.item_transaction_date and dummy.item_transaction_date >= base.item_transaction_date then 1 else 0 end) as VAR1, count(distinct base.item_id) as VAR2
    FROM
      base
      LEFT JOIN (
        SELECT
          *
        FROM
          base
      ) AS dummy ON dummy.user_id = base.user_id
      AND dummy.activation_date < base.item_transaction_date
    WHERE
      base.Transaction_id IS NOT NULL
      -- group by 1,2
  ),
  
  
  
  fullorpartial AS (
    SELECT DISTINCT
      base_transaction_id,
      base_user_id,
      base_Transaction_type,
      CASE
        WHEN count(DISTINCT base_item_id) = count(
          DISTINCT CASE
            WHEN item_transaction_date >= base_item_transaction_date THEN item_id
            ELSE NULL
          END
        ) THEN 'FULL'
        ELSE 'PARTIAL'
      END AS VAR1
    FROM
      base1
    GROUP BY
      1,
      2,
      3
    ORDER BY
      1 DESC
  )
  
 ,ttto_base as (
	SELECT DISTINCT
	  i.id as item_id,
	  i.bundle_id,
	  i.name AS item_name,
	  return_item_state,
	  i.composite_item_ID,
	  json_extract_path_text(i.pricing_details, 'basePrice') AS base_price,
	  i.user_id,
	  json_extract_path_text(i.user_details, 'contactNo') AS contact,
	  json_extract_path_text(i.user_details, 'name') AS user_name,
	  json_extract_path_text(i.user_details, 'emailId') AS emailId,
	  json_extract_path_text(i.user_details, 'displayId') AS fur_id,
	  i.activation_date + interval '330 minutes' AS activation_date,
	  CASE WHEN transaction_type = 'rent_to_purchase_item' THEN base.item_transaction_date 
	  		ELSE i.pickup_date END AS pickup_date,
	  i.is_migrated_for_evolve,
	  i.is_autopay_enabled,
	  'NA' AS ufdiscount_config,
	  code_2 AS discount_coupon,
	  base.item_transaction_date AS payment_date,
	  date (CURRENT_DATE) AS charge_till_date,
	  base.item_transaction_date AS applicable_on,
	  tto_pay::float AS "TTO_amount",
	  base.Transaction_type AS "Transaction_type",
	  Transaction_id,
	  VAR1 AS "Transaction_type_detail",
	  date (CURRENT_DATE) AS updated_at,
	  return_item_updated_at
	FROM
		order_management_systems_evolve.items as i 
	LEFT JOIN base
	ON i.id = base.item_id
	LEFT JOIN fullorpartial ON fullorpartial.base_transaction_id = base.Transaction_id
	AND base.Transaction_type = base_Transaction_type
	WHERE
	  Transaction_id IS NOT NULL
  )
  
, base_ AS (
  SELECT 
    i.id as item_ids, 
    i.user_id as user_ids,
    i.order_id,
    i.activation_date as activation_dates,
    t.*

  FROM 
    order_management_systems_evolve.items AS i
  LEFT JOIN 
    ttto_base AS t ON i.id = t.item_id
  WHERE 1=1
    AND i.vertical = 'FURLENCO_RENTAL'
    AND i.state <> 'CANCELLED'
)


,churn_counts AS (
  SELECT
    b1.item_ids,
    COUNT(distinct b2.item_ids) as later_items_count
  FROM
    base_ AS b1
  LEFT JOIN
    base_ AS b2 ON b1.user_ids = b2.user_ids
      AND b1.item_ids <> b2.item_ids
      AND b2.activation_dates < b1.pickup_date
      AND (b2.pickup_date IS NULL OR b2.pickup_date > b1.pickup_date)
  GROUP BY
    b1.item_ids
)
, final_tagged as (
SELECT
  b.*, 
  CASE
    WHEN b.pickup_date IS NULL THEN 'ACTIVE'
    WHEN cc.later_items_count > 0 THEN 'PARTIAL'
    ELSE 'FULL'
  END AS churn_flag
FROM
  base_ AS b
JOIN
  churn_counts AS cc ON b.item_ids = cc.item_ids

)
, ttto_base_mv as (
SELECT 
	ft.*, rr.start_date, rr.end_date,
    json_extract_path_text(monetary_components,'taxableAmount')::float/(ROUND((end_date - start_date)/30.40)) as taxable_amount,
    DATE_TRUNC('month',(end_date + 1))::date as revenue_loss_month,
    (end_date + 1)::date as revenue_loss_day,
    recognition_type,  
    dense_rank() over(partition by accountable_entity_id, accountable_entity_type order by start_date desc) as rnk, 
    (recognised_at + interval '330 minutes') as recognised_at
FROM final_tagged as ft 
LEFT JOIN furbooks_evolve.revenue_recognitions as rr 
ON ft.item_ids = rr.accountable_entity_id and rr.accountable_entity_type = 'ITEM'
WHERE 1=1 
AND rr.state not in ('CANCELLED','INVALIDATED')
)
  
  
  
-- attachment taxable_amount 

, aggregated_attachment as (
select tm.*, at.id as attachment_id, json_extract_path_text(monetary_components,'taxableAmount')::float/(ROUND((rr.end_date - rr.start_date)/30.40)) as attachment_taxable_amount
		,json_extract_path_text(at.pricing_details, 'basePrice') as attachment_base_price
        ,dense_rank() over(partition by accountable_entity_id, accountable_entity_type order by rr.start_date desc) as attach_rnk
        , MAX(CASE WHEN payment_date::date > (tm.start_date - 1) and payment_date::date < (tm.end_date + 2) THEN DATE_TRUNC('month',(tm.end_date + 1))::date END ) OVER(partition by item_ids) as loss_month
         , MAX(CASE WHEN payment_date::date > (tm.start_date - 1) and payment_date::date < (tm.end_date + 2) THEN (tm.end_date + 1)::date END ) OVER(partition by item_ids) as loss_day

from ttto_base_mv as tm 
left join order_management_systems_evolve.attachments as at 
ON tm.composite_item_id = at.composite_item_id
LEFT JOIN furbooks_evolve.revenue_recognitions as rr 
ON at.id = rr.accountable_entity_id and rr.accountable_entity_type = 'ATTACHMENT'
AND rr.state not in ('CANCELLED','INVALIDATED')
WHERE 1=1

)

-- item's vas 
, item_vas as (
    SELECT  vas.entity_id, vas.entity_type, vas.start_date as vas_item_start_date, vas.end_date as vas_item_end_date,
        it.composite_item_id, json_extract_path_text(monetary_components, 'taxableAmount')::float as taxableAmount,  ROUND((vas.end_date - vas.start_date) / 30.60) as tenures
        ,dense_rank() over(partition by entity_id, entity_type order by vas.start_date desc) as item_vas_rnk
        -- ,json_extract_path_text(monetary_components, 'taxableAmount')::float/nullif(ROUND((vas.end_date - vas.start_date)/30.60)) as monthly_item_taxable
    FROM order_management_systems_evolve.items as it 
    LEFT JOIN order_management_systems_evolve.Value_Added_Services AS vas
    ON vas.entity_id = it.id and vas.entity_type = 'ITEM'
    LEFT JOIN furbooks_evolve.Revenue_Recognitions as rr
    ON vas.id = rr.accountable_entity_id
    WHERE rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
    AND vas.type in ('FURLENCO_CARE_PROGRAM')
    AND vas.state <> 'CANCELLED'

)

-- attachment_vas 
,attachment_vas as (
    SELECT vas.entity_id, vas.entity_type, vas.start_date as vas_attach_start_date, vas.end_date as vas_attach_end_date
    ,at. composite_item_id, json_extract_path_text(monetary_components, 'taxableAmount')::float as attachment_taxableAmount, ROUND((vas.end_date - vas.start_date) / 30.60) as at_tenures
    ,dense_rank() over(partition by entity_id, entity_type order by vas.start_date desc) as attach_vas_rnk
    -- ,json_extract_path_text(monetary_components, 'taxableAmount')::float/nullif(ROUND((vas.end_date - vas.start_date) / 30.60),0) as monthly_attachment_taxable
    FROM order_management_systems_evolve.attachments as at 
    LEFT JOIN order_management_systems_evolve.Value_Added_Services AS vas
    ON vas.entity_id = at.id and vas.entity_type = 'ATTACHMENT'
    LEFT JOIN furbooks_evolve.Revenue_Recognitions as rr
    ON vas.id = rr.accountable_entity_id
    WHERE rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
    AND vas.type in ('FURLENCO_CARE_PROGRAM')
    AND vas.state <> 'CANCELLED'
    -- qualify dense_rank() over(partition by entity_id, entity_type order by vas.start_date desc) = 1
)
, monthly_cte_item_attach as (
select distinct iv.*, (taxableAmount/nullif(tenures,0)) as monthly_item_taxable_vas
    ,av.entity_id as attach_id ,av.attachment_taxableAmount, av.at_tenures, vas_attach_start_date, vas_attach_end_date
    ,(attachment_taxableAmount/nullif(at_tenures,0)) as monthly_attachment_taxable_vas, attach_vas_rnk
from item_vas as iv 
left join attachment_vas as av 
on iv.composite_item_id = av.composite_item_id
WHERE 1=1 
and (attach_vas_rnk = 1 OR attach_vas_rnk isnull)
AND item_vas_rnk = 1


)
, total_taxable_amount as (
SELECT distinct tv.*, taxableAmount as item_taxableamount_vas, tenures, vas_item_start_date, vas_item_end_date, monthly_item_taxable_vas, 
    attachment_taxableAmount as attachment_taxableamount_vas, at_tenures, vas_attach_start_date, vas_attach_end_date, monthly_attachment_taxable_vas,
    CASE WHEN tv.end_date <= vas_item_end_date THEN monthly_item_taxable_vas END as vas_item_tx,
    CASE WHEN tv.end_date <= vas_attach_end_date THEN monthly_attachment_taxable_vas END as vas_attach_tx
FROM aggregated_attachment as tv 
LEFT JOIN monthly_cte_item_attach as mta
ON tv.item_ids = mta.entity_id and entity_type = 'ITEM'
WHERE 1=1 
and attach_rnk = 1

)
, all_vas_and_item_attach as (
SELECT *, (taxable_amount::float + COALESCE(attachment_taxable_amount,0)::float + COALESCE(vas_item_tx,0)::float + COALESCE(vas_attach_tx,0)::float) as total_taxable_amount_value
FROM total_taxable_amount
)

, rental_final_output as (
 SELECT 
     *
     ,(pickup_date::date - end_date) as post_ctd_pickup_days, coalesce(loss_day, revenue_loss_day) as revenue_loss_day,  coalesce(loss_month, revenue_loss_month) as revenue_loss_month
     ,total_taxable_amount_value::float/(DATE_PART(day,last_day(revenue_loss_month))::float) as per_day_revenue
     exclude item_id, loss_month, revenue_loss_month, loss_day, revenue_loss_day
 FROM all_vas_and_item_attach
 WHERE 1=1 
 AND churn_flag <> 'ACTIVE' 
 )

 SELECT 
	rn.item_ids, rn.user_ids, rn.order_id, rn.activation_dates,
    rn.bundle_id, rn.item_name, rn.return_item_state, rn.composite_item_ID,
    rn.base_price, rn.user_id, rn.contact, rn.user_name,
    rn.emailId, rn.fur_id, rn.activation_date, rn.pickup_date,
    rn.is_migrated_for_evolve, rn.is_autopay_enabled, rn.ufdiscount_config, rn.discount_coupon,
    rn.payment_date, rn.charge_till_date, rn.applicable_on, rn.TTO_amount,
    rn.Transaction_type, rn.Transaction_id, rn.Transaction_type_detail, rn.updated_at,
    rn.return_item_updated_at, rn.churn_flag, rn.start_date, rn.end_date,
    rn.taxable_amount, rn.recognition_type, rn.rnk, rn.recognised_at,
    rn.attachment_id, rn.attachment_taxable_amount, rn.attach_rnk, rn.attachment_base_price,
    rn.tenures, rn.vas_item_start_date, rn.vas_item_end_date, rn.monthly_item_taxable_vas,
    rn.at_tenures, rn.vas_attach_start_date, rn.vas_attach_end_date, rn.monthly_attachment_taxable_vas,
    rn.total_taxable_amount_value, rn.post_ctd_pickup_days, rn.revenue_loss_day, rn.revenue_loss_month,
    rn.per_day_revenue, rn.vas_item_tx as item_taxableamount_vas, rn.vas_attach_tx as attachment_taxableamount_vas,
 	  it.charged_till_date as charged_till_date_from_item, 
    CURRENT_TIMESTAMP as refresh_date
 FROM rental_final_output as rn 
 LEFT JOIN order_management_systems_evolve.items as it 
 ON rn.item_ids = it.id ;
