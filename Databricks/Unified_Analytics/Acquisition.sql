

with base_return_item AS (
 -- Your existing base CTE
  SELECT
    items.id AS item_id,
    items.order_id,
    json_extract_path_text(items.user_details,'displayId') as fur_Id,
    items.user_id,
    items.Display_id as item_display_id, 
    ord.Display_id as ord_display_id,
    items.activation_date,
    items.created_at + interval '330 minutes' AS item_created_at,
   
    MIN(CASE WHEN return_items.state <> 'CANCELLED' THEN return_items.created_at + interval '330 minutes' END) AS return_date,
    MIN(CASE WHEN rtp_orders.state NOT IN ('CANCELLED') THEN rtp_orders.created_at + interval '330 minutes' END) AS rent_to_purchase_date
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
    items.id, items.order_id,
    json_extract_path_text(items.user_details,'displayId'),
    items.user_id, items.activation_date,
    (items.created_at + interval '330 minutes' ), item_display_id, ord_display_id
),

new_acquisitions AS (
  SELECT
    user_id, item_id, order_id,
    fur_id, activation_date, item_created_at,
    COALESCE(return_date, rent_to_purchase_date) AS termination_date,
    DENSE_RANK() OVER(PARTITION BY user_id ORDER BY order_id) AS rnk, item_display_id, ord_display_id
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
    fur_id, user_id, order_id, item_id, activation_date, 
    item_created_at, termination_date,
    has_active_previous_items_corr,
    MIN(previous_termination_date) OVER(PARTITION BY user_id, order_id) AS max_previous_termination_date,
    CASE WHEN ((item_created_at > max_previous_termination_date and max_previous_termination_date is not null and has_active_previous_items_corr = 0) OR rnk = 1) 
      THEN 'New' ELSE 'Upsell' END as acquisition_type,
    rnk, item_display_id, ord_display_id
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
  fur_id, order_id, item_id, activation_date, 
  item_created_at , termination_date,
  acquisition_type,
  acquisition_group_id,
  first_order_in_group
  ,MIN(activation_date) over(PARTITION BY fur_id,first_order_in_group) as acquisition_date, item_display_id, ord_display_id
FROM
  asb_calculation
)


----------------------------------------------------------------------------------------------
-- Delivered Revenue Query
----------------------------------------------------------------------------------------------


, base_item as (
select fur_id, order_id, item_id as accountable_entity_id, 'ITEM' as accountable_entity_type, activation_date, first_order_in_group, acquisition_date, acquisition_type
from acquisitions as acq 
where 1=1 

UNION ALL 

select distinct
    json_extract_path_text(user_details, 'displayId') as fur_id, at.order_id, at.id as attachment_id, 'ATTACHMENT' as accountable_entity_type, at.activation_date, first_order_in_group, acquisition_date, acq.acquisition_type
from acquisitions as acq 
LEFT JOIN order_management_systems_evolve.Attachments as at 
ON acq.order_id = at.order_id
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


) as finals


)
, vas_info as (
SELECT 
    v.id as vas_id, v.state as vas_state, v.order_id, v.entity_id, v.entity_type, v.start_date as activation_date, fur_id, v.start_date, v.end_date , 
    v.created_at + interval '330 minutes' as vas_created_at,
    json_extract_path_text(monetary_components, 'tax','total')::float/NULLIF(tenures::float, 0) as total_tax, 
    json_extract_path_text(monetary_components, 'taxableAmount')::float as taxable_Amount,

    CASE WHEN v.type in ('DELIVERY_CHARGE', 'AC_INSTALLATION_CHARGE') THEN json_extract_path_text(monetary_components, 'taxableAmount')::float
    ELSE json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0)  END as splitted_,
    
    json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0) as splitted_taxableAmount,
    
    vertical,
    json_extract_path_text(monetary_components,'discounts','0','code',true) as code_1,
    json_extract_path_text(monetary_components,'discounts','0','amount',true)::float as code_1_amount,
    json_extract_path_text(monetary_components,'discounts','1','code',true) as code_2,
    json_extract_path_text(monetary_components,'discounts','1','amount',true)::float as code_2_amount
     
FROM 
    vas_base_item_attachment as v 
JOIN furbooks_evolve.Revenue_Recognitions AS rr
ON rr.accountable_entity_id = v.id AND rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
and v.user_action_type = 'CART_CHECKOUT'
where vertical = 'FURLENCO_RENTAL'
and rr.state not in ('CANCELLED','INVALIDATED')
)
, final_output_delivered_revenue as (
select 
    distinct b.*, start_date, json_extract_path_text(monetary_components, 'taxableAmount')::float as taxable_Amount
    ,json_extract_path_text(monetary_components, 'tax','total')::float as total_tax
    ,( json_extract_path_text(monetary_components, 'taxableAmount')::float
    +json_extract_path_text(monetary_components, 'tax','total')::float) as taxable_tax_amount,
    -- ,dense_rank() over(partition by fur_id, rr.accountable_entity_id, rr.accountable_entity_type order by start_date) as rnk
    json_extract_path_text(monetary_components,'discounts','0','code',true) as code_1,
    json_extract_path_text(monetary_components,'discounts','0','amount',true)::float as code_1_amount,
    json_extract_path_text(monetary_components,'discounts','1','code',true) as code_2,
    json_extract_path_text(monetary_components,'discounts','1','amount',true)::float as code_2_amount
from base_item as b 
JOIN furbooks_evolve.Revenue_Recognitions as rr 
ON b.accountable_entity_id = rr.accountable_entity_id 
AND b.accountable_entity_type = rr.accountable_entity_type
where 1=1 
and rr.state not in ('CANCELLED','INVALIDATED')

qualify dense_rank() over(partition by fur_id, rr.accountable_entity_id, rr.accountable_entity_type order by start_date) = 1


UNION ALL 

SELECT distinct v.fur_id, v.order_id, vas_id, 'VALUE_ADDED_SERVICE' as accountable_entity_type, v.activation_date, first_order_in_group, acquisition_date,  acquisition_type, start_date
        ,splitted_taxableAmount, total_tax , (splitted_taxableAmount + total_tax) as taxable_tax_amount
        ,code_1, code_1_amount, code_2, code_2_amount
from vas_info as v 
JOIN acquisitions as acq 
ON v.order_id = acq.order_id
)

SELECT distinct *, current_timestamp as refreshed_at
	exclude first_order_in_group
FROM 
    final_output_delivered_revenue 
WHERE 1=1 

