CREATE OR REPLACE PROCEDURE Order_level_view_proc()

AS $$ 
BEGIN 

	CREATE TABLE analytics.order_level_view_new AS 
	
	(



--create materialized view order_level_view as
--
--drop materialized view order_level_view
--refresh materialized view order_level_view
--------------------------------------------------------------------------------------------------
-- New/Upsell Flag tagging 
--------------------------------------------------------------------------------------------------


WITH base_all_items AS (
  
  SELECT
    items.id AS item_id,
    items.order_id,
    json_extract_path_text(items.user_details,'displayId') as fur_Id,
    items.user_id,
    items.activation_date,
    items.created_at AS item_created_at,
    items.state AS item_current_state, -- Actual state of the item
    MIN(CASE WHEN return_items.state <> 'CANCELLED' THEN return_items.created_at END) AS actual_return_date,
    MIN(CASE WHEN rtp_orders.state NOT IN ('CANCELLED') THEN rtp_orders.created_at END) AS actual_rtp_date
  FROM
    order_management_systems_evolve.items AS items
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
   
  GROUP BY
    items.id, items.order_id,
    json_extract_path_text(items.user_details,'displayId'),
    items.user_id, items.activation_date,
    items.created_at, items.state -- Include item's own state
),

non_cancelled_order_properties AS (
  SELECT
    user_id,
    order_id,
    MAX(COALESCE(actual_return_date, actual_rtp_date)) AS order_actual_termination_date
  FROM base_all_items
  WHERE item_current_state NOT IN ('CANCELLED') 
  GROUP BY user_id, order_id
),

items_with_derived_params AS (
  -- For EVERY item (cancelled or not), calculate its 'New'/'Upsell'
  -- based on the history of NON-CANCELLED orders and items.
  SELECT
    bai.item_id,
    bai.order_id,
    bai.fur_Id,
    bai.user_id,
    bai.activation_date,
    bai.item_created_at,
    bai.item_current_state,
    COALESCE(bai.actual_return_date, bai.actual_rtp_date) AS item_actual_termination_date,

    -- is_first_wave_nc_order: 1 if this item's order is effectively the first in the non-cancelled sequence for the user.
    CASE 
      WHEN NOT EXISTS (
        SELECT 1 
        FROM base_all_items prev_orders_check
        WHERE prev_orders_check.user_id = bai.user_id
          AND prev_orders_check.order_id < bai.order_id -- Strictly preceding orders
          AND prev_orders_check.item_current_state NOT IN ('CANCELLED') -- That were not cancelled
      ) THEN 1 
      ELSE 0 -- Not the first effective non-cancelled order wave
    END AS is_first_wave_nc_order,

    -- max_prev_nc_order_termination_date: Max termination date from any PRECEDING NON-CANCELLED ORDER.
    (
      SELECT MAX(ncop.order_actual_termination_date)
      FROM non_cancelled_order_properties ncop
      WHERE ncop.user_id = bai.user_id
        AND ncop.order_id < bai.order_id -- Preceding orders that were themselves non-cancelled
    ) AS max_prev_nc_order_termination_date,
    
    -- has_active_items_in_prev_nc_orders: Checks for any non-terminated items 
    -- within PRECEDING orders that had at least one non-cancelled item.
    CASE 
      WHEN EXISTS (
        SELECT 1 
        FROM base_all_items prev_items -- Iterate through all items in preceding orders
        WHERE prev_items.user_id = bai.user_id
          AND prev_items.order_id < bai.order_id -- From strictly preceding orders
          AND prev_items.item_current_state NOT IN ('CANCELLED') -- The item itself must be non-cancelled
          AND COALESCE(prev_items.actual_return_date, prev_items.actual_rtp_date) IS NULL -- And it's not terminated
      ) THEN 1 
      ELSE 0 
    END AS has_active_items_in_prev_nc_orders

  FROM
    base_all_items bai
)

, output as (
-- Final SELECT to apply the 'New'/'Upsell' logic
SELECT distinct
  iwdp.fur_Id, 
  iwdp.order_id, 
  iwdp.item_id, 
  iwdp.activation_date, 
  iwdp.item_created_at, 
  iwdp.item_actual_termination_date AS termination_date, -- This item's own actual termination date
  iwdp.item_current_state,
  ord.state as order_state,
  
  CASE 
    WHEN (
      (iwdp.item_created_at > iwdp.max_prev_nc_order_termination_date AND iwdp.max_prev_nc_order_termination_date IS NOT NULL AND iwdp.has_active_items_in_prev_nc_orders = 0) 
      OR iwdp.is_first_wave_nc_order = 1 -- If it's the first effective non-cancelled order wave
    ) 
    THEN 'New' 
    ELSE 'Upsell' 
  END as acquisition_type
  
FROM items_with_derived_params iwdp
JOIN order_management_systems_evolve.orders as ord 
ON iwdp.order_id = ord.id 
WHERE 1=1 
    -- and fur_id = 'FUR14677250953'

)
 ,upsell_new as (
 SELECT distinct
    fur_id, order_id, item_created_at as order_created_date,acquisition_type
FROM
    output 
)



--------------------------------------------------------------------------------------------------
-- item and attachments 
--------------------------------------------------------------------------------------------------
,entities AS (
  SELECT  
      it.id AS entity_id,
      'ITEM' AS accountable_entity_type,
      it.name AS entity_name,
      it.order_id,
      it.state AS entity_state,
      it.activation_date,
      it.delivery_date,
      it.pickup_date,
      it.vertical,
      it.selected_fulfillment_date,
      json_extract_path_text(payment_details,'payableAfterPaymentOffers','byCashPreTax')::float/NULLIF(tenure_in_months::float,0) as taxableAmount,
      date(it.created_at + interval '330 minutes') AS entity_created_at,
      it.user_id
  FROM order_management_systems_evolve.items it
  
  UNION ALL
  
  SELECT  
      at.id AS entity_id,
      'ATTACHMENT' AS accountable_entity_type,
      at.name AS entity_name,
      at.order_id,
      at.state AS entity_state,
      activation_date,
      delivery_date,
      at.pickup_date,
      vertical,
      selected_fulfillment_date,
      json_extract_path_text(payment_details,'payableAfterPaymentOffers','byCashPreTax')::float/NULLIF(tenure_in_months::float,0) as taxableAmount,
      date(at.created_at + interval '330 minutes') AS entity_created_at,
      at.user_id
  FROM order_management_systems_evolve.attachments at
  
),

joined AS (
  SELECT
      e.*,
      ord.plan_id,
      ord.display_id AS order_display_id,
      ord.state AS order_state,
      ord.created_at + interval '330 minutes' AS ord_created_at,
      ord.user_id,
      json_extract_path_text(ord.user_details, 'displayId') AS fur_id,
      sa.city,
      rr.start_date,
      rr.end_date,
      rr.state AS rr_state,
      CASE WHEN e.accountable_entity_type = 'ITEM' THEN COALESCE(json_extract_path_text(rr.monetary_components, 'taxableAmount')::float, taxableAmount)
            WHEN e.accountable_entity_type = 'ATTACHMENT' THEN COALESCE(json_extract_path_text(rr.monetary_components, 'taxableAmount')::float, taxableAmount) END AS taxableAmount,
            
      dense_rank() OVER (PARTITION BY e.entity_id, e.accountable_entity_type ORDER BY rr.start_date) AS rn
      exclude e.taxableAmount
  FROM entities e
  JOIN order_management_systems_evolve.orders ord ON e.order_id = ord.id
  LEFT JOIN order_management_systems_evolve.snapshotted_addresses sa ON sa.id = ord.snapshotted_delivery_address_id
  LEFT JOIN furbooks_evolve.revenue_recognitions rr
    ON rr.accountable_entity_id = e.entity_id
    AND rr.accountable_entity_type = e.accountable_entity_type
    AND rr.state NOT IN ('CANCELLED', 'INVALIDATED')
  WHERE 1=1
    AND e.vertical = 'FURLENCO_RENTAL'
 
)

,relevant_transitions AS (
  SELECT *
  FROM order_management_systems_evolve.state_transitions
  WHERE entity_type = 'ORDER'
    AND ((from_state = 'AWAITING_PAYMENT' AND to_state = 'CANCELLED'))
)
, enrichment_transition as (
SELECT distinct
      st.entity_id as order_id, st.enrichments as enrichment
    FROM
      order_management_systems_evolve.state_transitions AS st
    WHERE 1=1 
    AND 
      st.entity_type = 'ORDER' AND to_state = 'CANCELLED'
)

--------------------------------------------------------------------------------------------------
-- item and attachment's VAS
--------------------------------------------------------------------------------------------------
  
,vas_base as (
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


) as final


)
, vas as (
SELECT 
    v.id as vas_id, v.state as vas_state, v.order_id, v.entity_id, v.entity_type, v.start_date as activation_date, fur_id, v.start_date, v.end_date , 
    v.created_at + interval '330 minutes' as vas_created_at,
    json_extract_path_text(monetary_components, 'tax','total')::float as total_tax, 
    json_extract_path_text(monetary_components, 'taxableAmount')::float as taxable_Amount,

    CASE WHEN v.type in ('DELIVERY_CHARGE', 'FLEXI_CANCELLATION', 'AC_INSTALLATION_CHARGE', 'UNLMTD_FLEXI_CANCELLATION') THEN json_extract_path_text(monetary_components, 'taxableAmount')::float
    ELSE json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0)  END as splitted_,
    json_extract_path_text(monetary_components, 'taxableAmount')::float/NULLIF(tenures::float, 0) as splitted_taxableAmount,
    
    vertical
     
FROM 
    vas_base as v 
JOIN furbooks_evolve.Revenue_Recognitions AS rr
ON rr.accountable_entity_id = v.id AND rr.accountable_entity_type = 'VALUE_ADDED_SERVICE'
and v.user_action_type = 'CART_CHECKOUT'
where vertical = 'FURLENCO_RENTAL'
)

,final_vas as (
select distinct v.*, ups.acquisition_type, o.state as order_state, o.created_at + interval '330 minutes' as ord_created_at
from vas as v 
JOIN upsell_new as ups 
ON ups.order_id = v.order_id
JOIN order_management_systems_evolve.orders as o 
ON o.id = v.order_id 
GROUP BY ALL
)
--------------------------------------------------------------------------------------------------
-- Final  
--------------------------------------------------------------------------------------------------
,final_base as (
	SELECT distinct jn.*
    , CASE WHEN st.to_state = 'CANCELLED'  THEN 'early_order_cancellation_flag' END as flg, acquisition_type, trim(both '{"}' from enrichment) as enrichment
    exclude jn.rn
FROM joined as jn
LEFT JOIN 
    relevant_transitions as st 
ON st.entity_id = jn.order_id 
LEFT JOIN upsell_new as ups 
ON ups.order_id = jn.order_id
LEFT JOIN enrichment_transition as et 
ON et.order_id = jn.order_id
WHERE rn = 1 

)

, final_out AS (
    SELECT
        entity_id,
        accountable_entity_type,
        order_id,
        order_state,
        ord_created_at,
        entity_state,
        activation_date,
        vertical, 
        entity_created_at,
        fur_id,
        taxableamount,
        
        acquisition_type
    FROM
        final_base
        
    UNION ALL
    
    SELECT
        vas_id,
        'VALUE_ADDED_SERVICES' AS accountable_entity_type,
        order_id,
        order_state,
        ord_created_at,
        vas_state,
        activation_date,
        vertical,
        vas_created_at,
        fur_id,
        
        splitted_taxableAmount as taxableamount,
        acquisition_type
    FROM
        final_vas
)
SELECT
    *, current_timestamp as refreshed_at
FROM
    final_out


) ; 
		DROP TABLE IF EXISTS analytics.order_level_view;
		ALTER TABLE analytics.order_level_view_new RENAME TO order_level_view;

	END; 
	$$ LANGUAGE plpgsql; 
	
	CALL Order_level_view_proc();
--------------------------------------------------------------------------------------------------
--comparing from joseph's query
--------------------------------------------------------------------------------------------------

--vas gap 1.4 lac
--total revenue gap for activation 6.25 lac
