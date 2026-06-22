CREATE OR REPLACE PROCEDURE fb_revenue_snapshot_monthly()
LANGUAGE plpgsql
AS $$
DECLARE
  full_table_name TEXT;
  sql_statement VARCHAR(MAX);
BEGIN
  -- Step 1: Generate the full, dynamic table name for the current month.
  -- Example: analytics.Fb_Revenue_Snapshotted_October1
  SELECT 'analytics.Fb_Revenue_Snapshotted_' || trim(to_char(getdate() + interval '330 minutes', 'Month')) || '1_' ||                  
  to_char(getdate() + interval '330 minutes','YYYY')
  INTO full_table_name;

  -- Step 2: Build the CREATE TABLE command as a single text string.
  -- Your entire SELECT query is placed after the 'AS'.
  -- NOTE: All single quotes (') from your original query are escaped by doubling them ('').
  sql_statement := 'CREATE TABLE ' || full_table_name || ' AS
    select
        distinct a.*,vas.name as vas_name,vas.state as vas_current_state,coalesce(i.hsn_code,atta.hsn_code) as hsn_code
        ,to_char(a.start_date,''DD-Mon-YYYY'') as start_date_new, to_char(a.end_date,''DD-Mon-YYYY'') as end_date_new
    from
        (select
            fb.*
            ,coalesce(uledger.medium_identifier,mit.medium_identifier) as medium_identifier
            ,coalesce(ritem.created_at,rat.created_at,pc.created_at) as Return_requested_date
            ,coalesce(ritem.fulfillment_date,rat.fulfillment_date,pct.updated_at) as Return_completed_date
            ,case when
            fb.recognised_at>= ''April 01, 2024''
            and fb.recognised_at <= date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date
            and fb.end_date>= ''April 01, 2024''
            and fb.recognised_at<fb.to_be_recognised_on then ''YES'' else ''NO'' end as Future_recog_flag
            ,case when vertical=''FURLENCO_RENTAL'' and npa.fur_id is not null then ''YES'' else ''NO'' end as NPA_CUSTOMER
        from analytics.fb_revenue fb
        left join
            (select a.id,trans_type,t.medium_identifier from
            (select id,''ORDER'' as trans_type,json_extract_path_text(payment_details,''id'') payment_Id from order_management_systems_evolve.Orders
            union all
            select id,''RENEWAL'' as trans_type,json_extract_path_text(payment_details,''id'') payment_Id from order_management_systems_evolve.renewals) a
            left join
            (select payment_id,medium_identifier from gringotts_evolve.transactions where status = 2) t on t.payment_id = a.payment_Id) mit
                on mit.id=fb.external_reference_id
                and mit.trans_type=fb.external_reference_type
            left join order_management_systems_evolve.return_items ritem
            on ritem.item_id=fb.accountable_entity_id and fb.accountable_entity_type=''ITEM'' and ritem.state!=''CANCELLED''
            left join order_management_systems_evolve.Plan_Cancellations pc
                on pc.plan_id=fb.accountable_entity_id and fb.accountable_entity_type=''PLAN'' and pc.state!=''CANCELLED''
            left join order_management_systems_evolve.Plan_Cancellations pct
                on pct.plan_id=fb.accountable_entity_id and fb.accountable_entity_type=''PLAN'' and pct.state=''COMPLETED''
            left join order_management_systems_evolve.return_attachments rat
                on rat.attachment_id=fb.accountable_entity_id and fb.accountable_entity_type=''ATTACHMENT''  and rat.state!=''CANCELLED''
            left join (select customer_plan_id,tenure_start_date,tenure_end_date,medium_identifier from analytics.unlmtd_ledger_V2) uledger
                on uledger.customer_plan_id=fb.accountable_entity_id
                and fb.accountable_entity_type=''PLAN''
                AND (fb.start_date+ interval ''330 minutes'') >= uledger.tenure_start_date
                AND (fb.end_date+ interval ''330 minutes'') >= uledger.tenure_start_date
                AND (fb.end_date+ interval ''330 minutes'') <= uledger.tenure_end_date
            left join (select distinct fur_id from analytics.npa_customers)  npa
                on npa.fur_id =fb.fur_id
                
	where 1=1
	and (fb.end_date >= ''April 01, 2024''	--start_date
	and fb.start_date <= date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date)
	    or 
-- mtp	    
	    (fb.recognised_at >= ''April 01, 2024''	--start_date
	    and fb.recognised_at <= date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date
	    and fb.end_date >=  ''April 01, 2024''		--start_date
	    and fb.recognised_at < fb.to_be_recognised_on
	    )
	    or 
	    (fb.recognised_at>= ''April 01, 2024''	--start_date
	    and fb.recognised_at <= date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date
	    and fb.recognised_at >= fb.to_be_recognised_on
	    )
	    
	) a
	
        
    left join
    order_management_systems_evolve.value_added_services vas
        on a.accountable_entity_id=vas.id
        and a.accountable_entity_type=''VALUE_ADDED_SERVICE''
    left join order_management_systems_evolve.items i
    on a.accountable_entity_id=i.id
    and a.accountable_entity_type=''ITEM''
    left join order_management_systems_evolve.attachments atta
    on a.accountable_entity_id=atta.id
    and a.accountable_entity_type=''ATTACHMENT''
    where  a.recognition_state not in (''CANCELLED'',''INVALIDATED'')
    and NPA_CUSTOMER=''NO''
    ;';

  -- Step 3: Execute the complete SQL command
  EXECUTE sql_statement;

END;
$$;

CALL fb_revenue_snapshot_monthly();

 SELECT 'analytics.Fb_Revenue_Snapshotted_' || trim(to_char(getdate() + interval '330 minutes', 'Month')) || '1_' ||                  
  to_char(getdate() + interval '330 minutes','YYYY')

