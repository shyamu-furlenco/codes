

WITH RECURSIVE sku_hierarchy (catalog_product_id, current_sku_id, sku_type, quantity) AS (
    -- 1. Anchor Member
    SELECT 
        pr.id,
        skus.id,
        skus.sku_type,
		1 as quantity
    FROM "plutus_evolve".Products pr
    JOIN "wmsl_evolve".skus skus ON skus.catalog_product_id = pr.id

    UNION ALL

    -- 2. Recursive Member
    SELECT 
        sh.catalog_product_id,
        comp.sku_id,
        child_skus.sku_type,
		comp.quantity
    FROM sku_hierarchy sh
    JOIN "wmsl_evolve".Sku_Composition_Units comp ON comp.parent_sku_id = sh.current_sku_id
    JOIN "wmsl_evolve".skus child_skus ON child_skus.id = comp.sku_id
    WHERE sh.sku_type in ('ITEM','ATTACHMENT')  -- Keeps recursing as long as it finds an ITEM
)
-- 3. Final selection and price mapping
, product_base_price as (
SELECT 
    sh.catalog_product_id,
    SUM(COALESCE(abp.unit_price*sh.quantity, 0)) AS unit_price
FROM sku_hierarchy sh
LEFT JOIN "wms_evolve".asset asset ON asset.wmsl_sku_id = sh.current_sku_id
LEFT JOIN "wms_evolve".asset_base_prices abp ON abp.asset_id = asset.id
WHERE sh.sku_type = 'WAREHOUSE_SKU'
GROUP BY 1
)

, base_return_item AS (
 -- Your existing base CTE
  SELECT
    items.id AS item_id, items.name as product_name,
    items.order_id,catalog_item_id,
    json_extract_path_text(items.user_details,'displayId') as fur_Id,
    items.user_id,
    items.Display_id as item_display_id, 
    ord.Display_id as ord_display_id,
    items.activation_date,
    json_extract_path_text(items.logistics_attributes_snapshot,'totalVolumeInCft') as cft,
    items.created_at + interval '330 minutes' AS item_created_at,
   
    MIN(CASE WHEN return_items.state <> 'CANCELLED' THEN return_items.created_at + interval '330 minutes' END) AS return_date,
    MIN(CASE WHEN rtp_orders.state NOT IN ('CANCELLED') THEN rtp_orders.created_at + interval '330 minutes' END) AS rent_to_purchase_date
    ,items.state as current_entity_state, items.delivery_date
   ,case when items.bundle_id is not null then items.bundle_id 
            else 
            case when items.bundle_id is null and items.composite_item_id is not null then items.composite_item_id 
            else 
            case when items.bundle_id is null and items.composite_item_id is null then items.id end end end as product_entity_id  
    ,case when items.bundle_id is not null then 'BUNDLE' 
            else 
            case when items.bundle_id is null and items.composite_item_id is not null then 'COMPOSITE_ITEM' 
            else 
            case when items.bundle_id is null and items.composite_item_id is null then 'ITEM' end end end as product_entity_type
    
    
  FROM
    order_management_systems_evolve.items AS items
LEFT JOIN order_management_systems_evolve.orders as ord 
on items.order_id = ord.id 
  LEFT JOIN 
    order_management_systems_evolve.return_items AS return_items 
    ON items.id = return_items.item_id
    AND return_items.state <> 'CANCELLED'
  LEFT JOIN
    order_management_systems_evolve.rent_to_purchase_items AS rtp_items
    ON items.id = rtp_items.item_id
  LEFT JOIN
    order_management_systems_evolve.rent_to_purchase_orders AS rtp_orders
    ON rtp_items.rent_to_purchase_order_id = rtp_orders.id
    AND rtp_orders.state NOT IN ('CANCELLED')
  WHERE
    items.vertical = 'FURLENCO_RENTAL'
    AND items.state NOT IN ('CANCELLED')
    AND ord.state not in ('CANCELLED', 'AWAITING_PAYMENT') 
    
   
  GROUP BY
    items.id, items.name, items.order_id, catalog_item_id,
    json_extract_path_text(items.user_details,'displayId'),
    items.user_id, items.activation_date, json_extract_path_text(items.logistics_attributes_snapshot,'totalVolumeInCft'),
    (items.created_at + interval '330 minutes' ), item_display_id, ord_display_id, items.state, items.delivery_date
     ,case when items.bundle_id is not null then items.bundle_id 
            else 
            case when items.bundle_id is null and items.composite_item_id is not null then items.composite_item_id 
            else 
            case when items.bundle_id is null and items.composite_item_id is null then items.id end end end   
    ,case when items.bundle_id is not null then 'BUNDLE' 
            else 
            case when items.bundle_id is null and items.composite_item_id is not null then 'COMPOSITE_ITEM' 
            else 
            case when items.bundle_id is null and items.composite_item_id is null then 'ITEM' end end end 
    
),

new_acquisitions AS (
  SELECT
    user_id, item_id, product_name, order_id, catalog_item_id, product_entity_id, product_entity_type, current_entity_state, delivery_date,
    fur_id, activation_date, item_created_at,
    COALESCE(return_date, rent_to_purchase_date) AS termination_date,
    DENSE_RANK() OVER(PARTITION BY user_id ORDER BY order_id) AS rnk, item_display_id, ord_display_id, cft
  FROM
    base_return_item
),

has_previous_item AS (
  SELECT 
    *,
    MAX(termination_date) OVER(
      PARTITION BY user_id 
      ORDER BY order_id, termination_date DESC
      ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
    ) AS previous_termination_date,
    
    CASE WHEN EXISTS (
      SELECT 1 
      FROM base_return_item b
      WHERE b.user_id = new_acquisitions.user_id
        AND b.order_id < new_acquisitions.order_id
        AND COALESCE(b.return_date, b.rent_to_purchase_date) IS NULL
    ) THEN 1 ELSE 0 END AS has_active_previous_items_corr
  FROM
    new_acquisitions
),

acquisition_types AS (
  SELECT
    fur_id, user_id, order_id, catalog_item_id, item_id, product_name,  activation_date, product_entity_id, product_entity_type, current_entity_state, delivery_date,
    item_created_at, termination_date,
    has_active_previous_items_corr,
    MIN(previous_termination_date) OVER(PARTITION BY user_id, order_id) AS max_previous_termination_date,
    CASE WHEN ((item_created_at > max_previous_termination_date and max_previous_termination_date is not null and has_active_previous_items_corr = 0) OR rnk = 1) 
      THEN 'New' ELSE 'Upsell' END as acquisition_type,
    rnk, item_display_id, ord_display_id, cft
  FROM has_previous_item
),

-- Identify active subscription groups (New orders and their subsequent Upsells)
subscription_groups AS (
  SELECT
    a.*,
    SUM(CASE WHEN a.acquisition_type = 'New' THEN 1 ELSE 0 END) OVER(
      PARTITION BY a.user_id 
      ORDER BY a.order_id
      ROWS UNBOUNDED PRECEDING
    ) AS acquisition_group_id
  FROM
    acquisition_types a
)

-- Calculating ASB for each subscription group
,asb_calculation AS (
  SELECT
    s.*,
    -- Additional tracking fields
    FIRST_VALUE(order_id) OVER(
      PARTITION BY user_id, acquisition_group_id
    ) AS first_order_in_group
  FROM
    subscription_groups s
)
-- Final output
, acquisitions as (
SELECT
  fur_id, user_id,  order_id, catalog_item_id,  item_id, product_name, activation_date,  product_entity_id, product_entity_type, current_entity_state, delivery_date,
  item_created_at , termination_date,
  acquisition_type,
  acquisition_group_id,
  first_order_in_group
  ,MIN(activation_date) over(PARTITION BY fur_id,first_order_in_group) as acquisition_date, item_display_id, ord_display_id, cft
FROM
  asb_calculation
)


----------------------------------------------------------------------------------------------
-- Delivered Revenue Query
----------------------------------------------------------------------------------------------


, base_item as (
select fur_id, user_id, order_id, acq.item_id as accountable_entity_id, 'ITEM' as accountable_entity_type, activation_date, first_order_in_group, acquisition_date, acquisition_type
		,catalog_item_id, product_name, ist.tenures::int,  product_entity_id, product_entity_type, current_entity_state, delivery_date
		,json_extract_path_text(json_extract_array_element_text(json_extract_path_text("snapshot",'paymentDetails','paid','paymentOffers'),0),'type') Payment_offer_flag,cft
from acquisitions as acq 
LEFT JOIN (SELECT * FROM analytics.item_state_transition where 1=1 
								and event_name = 'ORDER_PAYMENT_SUCCEEDED') as ist
ON ist.item_id = acq.item_id


UNION ALL 

select distinct
     json_extract_path_text(user_details, 'displayId') as fur_id, at.user_id, at.order_id, at.id as attachment_id, 'ATTACHMENT' as accountable_entity_type, at.activation_date, first_order_in_group, acquisition_date, acq.acquisition_type
	 ,at.catalog_item_id, at.name as product_name, ast.tenures::int
	 ,case when at.composite_item_id is not null then at.composite_item_id 
            else at.id end as product_entity_id
            
    ,case when at.composite_item_id is not null then 'COMPOSITE_ITEM'
            else 'ATTACHMENT' end as product_entity_type
    ,at.state as current_entity_state, at.delivery_date
	 ,json_extract_path_text(json_extract_array_element_text(json_extract_path_text("snapshot",'paymentDetails','paid','paymentOffers'),0),'type') Payment_offer_flag,
	 json_extract_path_text(at.logistics_attributes_snapshot,'totalVolumeInCft') as cft
from acquisitions as acq 
LEFT JOIN order_management_systems_evolve.Attachments as at 
ON acq.order_id = at.order_id
LEFT JOIN (SELECT * FROM analytics.Attachment_State_Transitions WHERE 1=1 
							and event_name = 'ORDER_PAYMENT_SUCCEEDED') as ast 
ON ast.attachment_id = at.id 
where 1=1 
and at.id is not null

)
--------------------------------------------------------------------------------------------------
-- item and attachment's VAS
--------------------------------------------------------------------------------------------------
  
,vas_base_item_attachment as (
SELECT *
FROM (
 SELECT
  vas.id,
  vas.entity_id,
  vas.entity_type,
  vas.user_action_type,
  vas.state,
  vas.name,
  vas.type,
  json_extract_path_text(i.user_details, 'displayId') AS fur_id,
  vas.start_date,
  vas.end_date,
  ROUND((end_date - start_date) / 30.45) AS tenures,
  vas.created_at,
  i.order_id
FROM order_management_systems_evolve.value_added_services AS vas
JOIN order_management_systems_evolve.items i
  ON i.id = vas.entity_id
WHERE vas.entity_type = 'ITEM'
  AND vas.state NOT IN ('CANCELLED')
  AND vas.user_action_type = 'CART_CHECKOUT'
  -- AND entity_id = 2071494


UNION ALL

SELECT
  vas.id,
  vas.entity_id,
  vas.entity_type,
  vas.user_action_type,
  vas.state,
  vas.name,
  vas.type,
  json_extract_path_text(a.user_details, 'displayId') AS fur_id,
  vas.start_date,
  vas.end_date,
  ROUND((end_date - start_date) / 30.45) AS tenures,
  vas.created_at,
  a.order_id
FROM order_management_systems_evolve.value_added_services AS vas
JOIN order_management_systems_evolve.attachments a
  ON a.id = vas.entity_id
WHERE vas.entity_type = 'ATTACHMENT'
  AND vas.state NOT IN ('CANCELLED')
  AND vas.user_action_type = 'CART_CHECKOUT'



) as finals


)
, vas_info as (
SELECT 
    v.entity_id, v.entity_type,
    COALESCE(date(v.start_date),date(v.created_at + interval '330 minutes')) as vas_date,
    SUM(COALESCE(CASE WHEN v.type = 'FURLENCO_CARE_PROGRAM' THEN json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0) END,0)) as splitted_taxableAmount,
	SUM(COALESCE(CASE WHEN v.type = 'AC_INSTALLATION_CHARGE' THEN json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0) END,0)) as Installation_charge,
    SUM(COALESCE(CASE WHEN v.type = 'DELIVERY_CHARGE' THEN json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0) END,0)) as Delivery_charge
     
FROM 
    vas_base_item_attachment as v 
JOIN furbooks_evolve.Revenue_Recognitions AS rr
ON rr.accountable_entity_id = v.id AND rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
where vertical = 'FURLENCO_RENTAL'
and rr.state not in ('CANCELLED','INVALIDATED')
GROUP BY ALL 

)
, final_output_delivered_revenue as (
select 
    distinct b.*, rr.start_date, json_extract_path_text(monetary_components, 'taxableAmount')::float as Ebvmr_pre_tax
    ,json_extract_path_text(monetary_components, 'tax','total')::float as total_tax
    ,( json_extract_path_text(monetary_components, 'taxableAmount')::float
    +json_extract_path_text(monetary_components, 'tax','total')::float) as Ebvmr_post_tax
	,(json_extract_path_text(monetary_components, 'taxableAmount')::float 
	+ coalesce(splitted_taxableAmount,0) + coalesce(installation_charge,0) + coalesce(delivery_charge,0)) as ebvmr_with_vas,
	splitted_taxableAmount as item_vas_monthly_pre,
	Installation_charge, Delivery_charge,
	vi.vas_date,
    -- ,dense_rank() over(partition by fur_id, rr.accountable_entity_id, rr.accountable_entity_type order by start_date) as rnk
    json_extract_path_text(monetary_components,'discounts','0','code',true) as code_1,
    json_extract_path_text(monetary_components,'discounts','0','amount',true)::float as code_1_amount,
    json_extract_path_text(monetary_components,'discounts','1','code',true) as code_2,
    json_extract_path_text(monetary_components,'discounts','1','amount',true)::float as code_2_amount,
	json_extract_path_text(monetary_components,'discounts','2','amount',true)::float as code_3_amount,
	json_extract_path_text(monetary_components,'discounts','3','amount',true)::float as code_4_amount,
	json_extract_path_text(monetary_components,'discounts','4','amount',true)::float as code_5_amount,
	json_extract_path_text(monetary_components,'discounts','5','amount',true)::float as code_6_amount
from base_item as b 
JOIN furbooks_evolve.Revenue_Recognitions as rr 
ON b.accountable_entity_id = rr.accountable_entity_id 
AND b.accountable_entity_type = rr.accountable_entity_type
LEFT JOIN vas_info as vi 
ON vi.entity_id = b.accountable_entity_id and vi.entity_type = b.accountable_entity_type 
where 1=1 
and rr.state not in ('CANCELLED','INVALIDATED')
qualify dense_rank() over(partition by b.fur_id, rr.accountable_entity_id, rr.accountable_entity_type order by rr.start_date) = 1

)

SELECT distinct bi.*, ord.snapshotted_delivery_address_id,
(coalesce(code_1_amount,0) + coalesce(code_2_amount,0) + coalesce(code_3_amount,0) + coalesce(code_4_amount,0) + coalesce(code_5_amount,0) + coalesce(code_6_amount,0)) as total_discount_amount

	,CASE     
        WHEN code_2 in ('FUR500')
            then 'FUR500'
        WHEN code_1 in ('FUR750')
            THEN 'FUR750'
        ELSE 'No'
    END as FUR_Coupon_flag,
	
	json_extract_path_text(ord.payment_details,'id') as payment_id,
	json_extract_path_text(ord.payment_details,'payable','total') as entire_order_amt,
	json_extract_path_text(ord.payment_details,'payableAfterPaymentOffers','total') as entire_order_amt_post_ncemi,
	ord.created_at + interval '330 minutes' as order_created_date,
	sa.city, 
	CASE WHEN acquisition_date = activation_date THEN 'New' ELSE 'Upsell' END as flag_based_on_UA
	,unit_price as asset_cost, current_timestamp as refreshed_at
	exclude first_order_in_group, acquisition_date
FROM 
    final_output_delivered_revenue as bi
LEFT JOIN order_management_systems_evolve.Orders as ord 
ON ord.id = bi.order_id
LEFT JOIN order_management_systems_evolve.Snapshotted_Addresses as sa 
ON sa.id = ord.snapshotted_delivery_address_id
LEFT JOIN product_base_price pbp on pbp.catalog_product_id = bi.catalog_item_id
WHERE accountable_entity_id = 2455523