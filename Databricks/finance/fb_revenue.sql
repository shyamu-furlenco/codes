CREATE OR REPLACE PROCEDURE public.fb_revenue()
 LANGUAGE plpgsql
AS $$
 BEGIN
 DROP table IF EXISTS analytics.fb_revenue cascade;
 CREATE TABLE analytics.fb_revenue AS
  (
 select 
      ig.customer_identifier as fur_id 
      ,rr.vertical
      ,ig.user_Id
      ,c.name as city
      ,rr.external_reference_type
      ,rr.external_reference_id
      ,coalesce(o.created_at,r.created_at) as external_reference_created_at
      ,rr.accountable_entity_id
      ,rr.accountable_entity_type
      ,coalesce(i.name,p.name,a.name,vas.name) as entity_name
      ,coalesce(i.state,p.state,a.state,vas.state) as current_state_product
      ,json_extract_path_text(rr.monetary_components,'taxableAmount') as taxableAmount
      ,coalesce(i.Charged_till_date,p.Charged_till_date,a.Charged_till_date,vas.end_date) as Charged_till_date
      ,case when json_extract_path_text(rr.monetary_components,'tax','breakup','igst','rate')!=0 then 'yes' else 'no' end as is_igst_applicable
      ,json_extract_path_text(rr.monetary_components,'tax','breakup','igst','rate') as igst_rate
      ,json_extract_path_text(rr.monetary_components,'tax','breakup','sgst','rate') as sgst_rate
      ,json_extract_path_text(rr.monetary_components,'tax','breakup','cgst','rate') as cgst_rate
      ,rr.start_date 
      ,rr.end_date 
      ,rr.state as recognition_state
      ,rr.recognised_at
      ,rr.to_be_recognised_on
      ,recognition_type 
      ,json_extract_path_text(rr.monetary_components,'tax','total') as total_tax
      ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),3),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),3),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),4),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),4),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),5),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),5),'amount')
         when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),6),'code')='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),6),'amount')
         else '0' end as ncemi_discount
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'code') end as code_1
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),0),'amount') end as code_1_amount
    
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'code') end as code_2
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),1),'amount') end as code_2_amount
    
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'code') end as code_3
     ,case when json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'code')!='NCEMI' then json_extract_path_text(json_extract_array_element_text(json_extract_path_text(rr.monetary_components,'discounts'),2),'amount') end as code_3_amount
    
     ,(coalesce(nullif(ncemi_discount,'')::float, 0)
         + coalesce(nullif(code_1_amount,'')::float, 0)
         + coalesce(nullif(code_2_amount,'')::float, 0)
         + coalesce(nullif(code_3_amount,'')::float, 0)) as total_discounts_incl_ncemi
 from 
     furbooks_evolve.revenue_recognitions rr 
 left join furbooks_evolve.Invoiceable_Groups ig 
     on rr.invoiceable_group_id=ig.id
 left join panem_evolve.Cities c 
     on ig.city_id=c.id
 left join order_management_systems_evolve.items i 
     on i.id=rr.accountable_entity_id and rr.accountable_entity_type='ITEM'
 left join order_management_systems_evolve.plans p 
     on p.id=rr.accountable_entity_id and rr.accountable_entity_type='PLAN'
 left join order_management_systems_evolve.attachments a
     on a.id=rr.accountable_entity_id and rr.accountable_entity_type='ATTACHMENT'
 left join order_management_systems_evolve.value_added_services vas
     on vas.id=rr.accountable_entity_id and rr.accountable_entity_type='VALUE_ADDED_SERVICES'
 left join order_management_systems_evolve.orders o 
     on o.id=rr.external_reference_id and rr.external_reference_type='ORDER'
 left join order_management_systems_evolve.renewals r 
     on r.id=rr.external_reference_id and rr.external_reference_type='RENEWAL'
 where
     rr.deleted_at is null
 );

 END;
 $$
