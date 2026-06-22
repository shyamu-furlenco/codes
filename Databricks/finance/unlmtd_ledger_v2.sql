
 with UNLMTD_PLAN_TENURE_LEDGER_1M as 
    (
    with base as 
        (SELECT 
            entity_id,
            SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureStartDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureStartDate":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureStartDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureStartDate":') FOR LENGTH("Snapshot"::TEXT))) - 1) Tenure_Start_Date ,
            SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureEndDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureEndDate":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureEndDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureEndDate":') FOR LENGTH("Snapshot"::TEXT))) - 1) Tenure_end_Date 
            ,SUBSTRING("Snapshot"::TEXT FROM POSITION('"paymentDetails":{"id":' IN "Snapshot"::TEXT) + LENGTH('"paymentDetails":{"id":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"paymentDetails":{"id":' IN "Snapshot"::TEXT) + LENGTH('"paymentDetails":{"id":') FOR LENGTH("Snapshot"::TEXT))) - 1) Payment_id 
            ,SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureInMonths":' IN "Snapshot"::TEXT) + LENGTH('"tenureInMonths":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureInMonths":' IN "Snapshot"::TEXT) + LENGTH('"tenureInMonths":') FOR LENGTH("Snapshot"::TEXT))) - 1) Tenure_in_months 
            ,rank() over (partition by entity_id order by created_at desc) ranker
        FROM order_management_systems_evolve.state_transitions
        WHERE entity_type = 'PLAN'
          AND to_state = 'ACTIVATED'
          and from_state='FULFILLMENT_IN_PROGRESS'
          )

    select * from base where ranker=1

    ),
UNLMTD_PLAN_TENURE_LEDGER_renewal as 
    (
    with base as 
        (SELECT 
            entity_id,
            SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureStartDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureStartDate":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureStartDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureStartDate":') FOR LENGTH("Snapshot"::TEXT))) - 1) Tenure_Start_Date ,
            SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureEndDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureEndDate":') FOR POSITION(',' IN SUBSTRING("Snapshot"::TEXT FROM POSITION('"tenureEndDate":' IN "Snapshot"::TEXT) + LENGTH('"tenureEndDate":') FOR LENGTH("Snapshot"::TEXT))) - 1) Tenure_end_Date 
        FROM order_management_systems_evolve.state_transitions
        WHERE entity_type = 'RENEWAL'
          AND to_state = 'APPLIED'
          and from_state='FUTURE'
          --and entity_id=7363
          )

    select * from base
    ),
tax_rates as 
(
select 
id as plan_id
,json_extract_path_text(pricing_details,'taxDetails','cgstPercentage') as Cgst_percentage
,json_extract_path_text(pricing_details,'taxDetails','sgstPercentage') as Sgst_percentage
,json_extract_path_text(pricing_details,'taxDetails','igstPercentage') as Igst_percentage
from order_management_systems_evolve.plans

),

ledger_1 as 
(       
    with ss_id_mapper as
        (select 
            p.id as Customer_plan_id,
            spc.subscription_plan_id,
            case when json_extract_path_text(p.catalog_plan_snapshot,'lencoUnlmtdPlanReferences','subscriptionSaleId')=''
                then json_extract_path_text(p.Lenco_Unlmtd_Plan_References,'subscriptionSaleId')
                else json_extract_path_text(p.catalog_plan_snapshot,'lencoUnlmtdPlanReferences','subscriptionSaleId')
                end as subscriptionSaleId
        from 
            
            order_management_systems_evolve.Plans p
            inner join 
                lenco_unlimited.Subscription_Sales ss
                    on ss.id=(case when json_extract_path_text(p.catalog_plan_snapshot,'lencoUnlmtdPlanReferences','subscriptionSaleId')=''
                                then json_extract_path_text(p.Lenco_Unlmtd_Plan_References,'subscriptionSaleId')
                                else json_extract_path_text(p.catalog_plan_snapshot,'lencoUnlmtdPlanReferences','subscriptionSaleId')
                                end )
            inner join 
                pandora_evolve.subscription_plan_cycles spc
                    on spc.unlmtd_subscription_sale_id = ss.id
        where 
            p.is_migrated_for_evolve='true'),    
            
            
            
        abc as 
        (
            select 
                spc.id as "spc_id"
                ,sp.user_id as "user_id"
                ,u.identifier as "identifier"
                ,u.contact_no
                ,u.first_name
                ,u.email_id
                ,spc.subscription_plan_id
                ,spc.state AS "SPC_STATE"
                ,sp.activated_at
                ,sp.cancelled_at
                ,spc.start_date
                ,case 
                    when spc.state!='cancelled' then spc.end_date 
                    else dateadd('month',cp.tenure_in_months,spc.start_date)-1 
                    end as "end_date"
                ,(spc.purchase_date+ interval '330 minutes') as purchase_date
                ,ss.id as ss_id
                ,cp.tenure_in_months
                ,pl.name as "Plan_name"
                ,cppc.sale_price
                ,pay.payment_amount as payableAfterPaymentOffers
                ,pay.gringotts_payment_id
                ,row_number () over (partition by sp.user_id,spc.subscription_plan_id  order by spc.purchase_date) 
            from 
                pandora_evolve.subscription_plan_cycles spc
            inner join 
                pandora_evolve.subscription_plans sp 
                on spc.subscription_plan_id = sp.id
            inner join 
                lenco_unlimited.subscription_sales ss 
                on spc.unlmtd_subscription_sale_id = ss.id
            inner join 
                lenco_unlimited.payments pay 
                on ss.id = pay.entity_id
            and pay.entity_type = 'SubscriptionSale'
            left join 
                panem_evolve.users u 
                on u.id = sp.user_id
            inner join 
                lenco_unlimited.city_plans cp 
                on cp.id = spc.unlmtd_city_plan_id
            inner join 
                lenco_unlimited.plans pl 
                on pl.id = cp.plan_id
            inner join 
                lenco_unlimited.city_plan_price_codes cppc 
                on cppc.id = spc.unlmtd_city_plan_price_code_id
                and pay.status = 'COMPLETE'
            
                
            order by 2,3,5
        ),
        
        base as
        (
            select 
                a.*
                ,c.medium_identifier as razorpay_payment_id
                ,(listagg(vas_pack,', ') within group (order by a.spc_id))::text as vas_packs
                ,(listagg(vas_price,', ') within group (order by a.spc_id))::text as vas_prices
            from abc as a
            left join
            (
                select 
                    vap.subscription_plan_cycle_id, 
                    sp.name as vas_pack, 
                    sp.sale_price as vas_price
                from pandora_evolve.value_added_packs vap
                inner join lenco_unlimited.service_packs sp on sp.id = vap.unlmtd_reference_id
                where 1=1 
                and sp.type!='ZERO_PRICE'
                group by 1,2,3
                order by 1
            ) as b
            on a.spc_id=b.subscription_plan_cycle_id
            left join
                cms.transactions as c
            on a.gringotts_payment_id=c.payment_id
            where 1=1
            and c.status in (2,3)
            group by 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21
            order by user_id, start_date
        )
        
        select 
                Customer_plan_id
                ,spc_id
                ,user_id
                ,identifier as fur_id
                ,contact_no
                ,first_name
                ,email_id
                ,b.subscription_plan_id as old_subscription_plan_id
                ,SPC_STATE
                ,start_date as Tenure_Start_Date
                ,end_date as tenure_end_date
                ,purchase_date
                ,ss_id
                ,activated_at
                ,tenure_in_months
                ,Plan_name
                ,case when (sale_price>=0 or sale_price<0) then sale_price::text end as sale_price
                ,case when (payableAfterPaymentOffers>=0 or payableAfterPaymentOffers<0) then payableAfterPaymentOffers::text end as payableAfterPaymentOffers
                ,gringotts_payment_id
                ,'migrated' as mig_state
                --,razorpay_payment_id
                ,vas_packs
                ,vas_prices
        from base b
        left join 
                ss_id_mapper ssm 
                on ssm.subscription_plan_id=b.subscription_plan_id
        where spc_id not in ('12070','12131','12034','12119','7243','12070','12127','12062','12060','12130')
        and spc_state!='future'
        order by purchase_date




),

ledger_2 as 

        (
        with base as 
    (
    Select 
        p.id as Customer_plan_id,
        p.state as plan_status,
        (p.created_at + interval '330 minutes') as plan_created_date,
        u.contact_no,
        u.id as user_id,
        u.identifier as fur_id,
        p.name as plan_name,
        u.first_name,
        u.Last_name,
        u.email_id,
        p.created_at,
        cast(ultl.Tenure_in_months as int) as Tenure_in_months,
        date(REPLACE(ultl.Tenure_Start_Date, '"', '')) AS Tenure_Start_Date,
        date(REPLACE(ultl.tenure_end_date, '"', '')) AS tenure_end_date,
        sa.city,
        sa.address
        ,json_extract_path_text(p.Lenco_Unlmtd_Plan_References,'cityPlanId') as city_plan_id
        ,coalesce(pay.id,json_extract_path_text(p.payment_details,'id')::int) as payment_id
        , json_extract_path_text(p.pricing_details,'basePrice') as sale_price
        , json_extract_path_text(p.payment_details,'payableAfterPaymentOffers','total') as payableAfterPaymentOffers
        ,case 
            when ((json_extract_path_text(p.payment_details,'payable','total')='' ))
            then 0
            else 1
            end as payableAfterPaymentOffers_flag,
        (pay.created_at + interval '330 minutes') as purchase_date,
        p.activation_date as activated_at,
        pay.user_action_type,
        'non-migrated' as mig_state
    from 
        order_management_systems_evolve.Plans p 
        left join
        panem_evolve.Users u on p.user_id=u.id
        left join 
            order_management_systems_evolve.Snapshotted_Addresses sa on p.snapshotted_delivery_address_id=sa.id
        left join UNLMTD_PLAN_TENURE_LEDGER_1M ultl 
            on ultl.entity_id=p.id
        left join 
            gringotts_evolve.Payments pay 
            on pay.id=ultl.payment_id
        left join gringotts_evolve.transactions
             on pay.id = transactions.payment_id
    where is_migrated_for_evolve='false'
        

        
            
    ),
    vas as 
    (
    select 
        entity_id,(listagg(vas_pack,', ') within group (order by entity_id))::text as vas_packs
        ,(listagg(vas_price,', ') within group (order by entity_id))::text as vas_prices
    from 
        (select 
            entity_id,
            name as vas_pack,
            json_extract_path_text(pricing_details,'basePrice')  as vas_price
        from order_management_systems_evolve.Value_Added_Services
        where 
            entity_type='PLAN' 
            and state in ('ACTIVE','EXPIRED')
            and user_action_type!='RENEWAL_TRANSACTION')
    group by 1
    )
    
    select 
        Customer_plan_id,
        null as "spc_id",
        user_id,
        fur_id,
        contact_no,
        first_name,
        email_id,
        null as old_subscription_plan_id,
        plan_status as SPC_STATE, 
        Tenure_Start_Date,
        tenure_end_date,
        purchase_date,
        null as ss_id,
        activated_at,
        Tenure_in_months,
        Plan_name,
        sale_price,
        payableAfterPaymentOffers,
        payment_id as gringotts_payment_id,
        mig_state
        ,vas_packs
        ,vas_prices
    from 
        base f 
        left join vas v 
        on f.Customer_plan_id=v.entity_id
    where 
        f.payableAfterPaymentOffers_flag=1
    order by 
        user_id,1
    
        ),

ledger_renewals as
    (with vas as 
    (
        select 
            user_action_id
            ,(listagg(vas_pack,', ') within group (order by user_action_id))::text as vas_packs
            ,(listagg(vas_price,', ') within group (order by user_action_id))::text as vas_prices
        from 
            (select 
                user_action_id,
                name as vas_pack,
                json_extract_path_text(pricing_details,'basePrice')  as vas_price
            from order_management_systems_evolve.Value_Added_Services
            where 
                entity_type='PLAN' 
                 and state in ('ACTIVE','EXPIRED','PENDING')
                and 
                user_action_type='RENEWAL_TRANSACTION')
        group by 1
    ),
    
    Renewals as 
      ( select 
            r.entity_id as Customer_plan_id,
            r.state as plan_status,
            r.renewal_transaction_id,
            (p.created_at + interval '330 minutes') as plan_created_date,
            u.contact_no,
            u.id as user_id,
            u.identifier as fur_id,
            p.name as plan_name,
            u.first_name,
            u.Last_name,
            u.email_id,
            p.created_at,
            r.tenure_in_months,
            
            date(REPLACE(uptlr.Tenure_Start_Date, '"', '')) AS Tenure_Start_Date,
            date(REPLACE(uptlr.tenure_end_date, '"', '')) AS tenure_end_date,
            
            --r.applicable_on as Tenure_Start_Date,
            --DATEADD('month', r.tenure_in_months, r.applicable_on) as tenure_end_date,
            sa.city,
            sa.address
            ,json_extract_path_text(p.Lenco_Unlmtd_Plan_References,'cityPlanId') as city_plan_id
            ,pay.id as payment_id,
            (pay.created_at + interval '330 minutes') as purchase_date,
            pay.user_action_type,
            json_extract_path_text(r.pricing_details,'basePrice') as sale_price,
            json_extract_path_text(r.payment_details,'payableAfterPaymentOffers','total') as payableAfterPaymentOffers,
            'non-migrated-ren' as mig_state
        
        from 
            order_management_systems_evolve.Renewals r 
            left join 
                order_management_systems_evolve.Plans p 
                    on p.id=r.entity_id 
            left join 
            panem_evolve.Users u on p.user_id=u.id
            left join 
                UNLMTD_PLAN_TENURE_LEDGER_renewal uptlr on uptlr.entity_id=r.id
            left join 
            order_management_systems_evolve.Snapshotted_Addresses sa on p.snapshotted_delivery_address_id=sa.id
            inner join 
            gringotts_evolve.Payments pay 
                on pay.id=JSON_EXTRACT_PATH_TEXT(r.payment_details, 'id') and pay.status=2
        where vertical='UNLMTD')
        
    select 
        Customer_plan_id,
            null as "spc_id",
            user_id,
            fur_id,
            contact_no,
            first_name,
            email_id,
            null as old_subscription_plan_id,
            plan_status as SPC_STATE,
            Tenure_Start_Date,
            tenure_end_date,
            purchase_date,
            null as ss_id,
            null as activated_at,
            tenure_in_months,
            Plan_name,
            sale_price,
            payableAfterPaymentOffers,
            payment_id as gringotts_payment_id,
            mig_state
            ,vas_packs
            ,vas_prices
            
            from renewals r
            left join vas v 
                on r.renewal_transaction_id=v.user_action_id
        
         ),

    
final as 
    (
    select * from ledger_2 
    union 
    select * from ledger_1 
    union 
    select * from ledger_renewals 
    ),
    

    
    
    
    

final_2 as 
    
(select 
            rank() over (partition by f.User_id order by f.purchase_date) as transactions,
            case when rank() over (partition by f.User_id,f.Customer_plan_id order by f.purchase_date)>=2 then 'RENEWAL' else 'ACQ' end as ren_acq_flag, -- changed
            f.Customer_plan_id,
            "spc_id",
            f.user_id,
            fur_id,
            contact_no,
            first_name,
            email_id,
            f.old_subscription_plan_id,
            coalesce(p.state,s.sp_state) as sp_state,
            SPC_STATE, 
            coalesce(sp.cancelled_at,pc.created_at) as plan_cancelled_at , 
            coalesce((f.activated_at+ interval '330 minutes'),(b.activated_at+ interval '330 minutes')) as activated_at,
            (f.Tenure_Start_Date+ interval '330 minutes') as Tenure_Start_Date,
            (f.tenure_end_date+ interval '330 minutes') as tenure_end_date,
            f.purchase_date,
            ss_id,
            f.tenure_in_months,
            Plan_name,
            sale_price,
            --payableAfterPaymentOffers, can be added later if required
            coalesce(panm.Amount,pam.Amount) as final_amount,
            gringotts_payment_id,
            coalesce(t.medium_identifier,cms_t.medium_identifier) as medium_identifier,
            mig_state
            ,vas_packs
            ,vas_prices
            ,coalesce(panm.Amount,pam.Amount) as payment_amount
            ,coalesce(t.Amount,cms_t.Amount) as transaction_amount
            ,(payment_amount-transaction_amount) as ncemi_discount
    
from 
    final f 
    left join 
        (
        select Customer_plan_id,min(Tenure_Start_Date) as activated_at from final group by 1
        ) b 
        on b.Customer_plan_id=f.Customer_plan_id
    left join 
        (
        select old_subscription_plan_id,case when SPC_state='APPLIED' then 'active' else SPC_state end as SP_state
        from 
            (
            select old_subscription_plan_id,SPC_state,rank() over (partition by old_subscription_plan_id order by purchase_date desc) as ranker
            from final
            )
        where ranker=1
        ) s 
        on s.old_subscription_plan_id=f.old_subscription_plan_id
    left join 
    (select payment_id,medium_identifier,payment_gateway_amount as amount from gringotts_evolve.Transactions where status=2) t 
        on t.payment_id=f.gringotts_payment_id and f.mig_state!='migrated'
    left join 
    (select payment_id,medium_identifier,json_extract_path_text(Response_Params,'amount')*0.01 as amount from cms.Transactions where status=2) cms_t
        on cms_t.payment_id=f.gringotts_payment_id and f.mig_state='migrated'
    left join 
        order_management_systems_evolve.Plan_Cancellations pc 
        on pc.plan_id=f.Customer_plan_id and pc.state='COMPLETED'
    left join 
        pandora_evolve.subscription_plans sp 
        on sp.id=f.old_subscription_plan_id
    left join 
        gringotts_evolve.Payments panm on panm.id=f.gringotts_payment_id  and panm.status=2 and f.mig_state!='migrated'
    left join 
        cms.Payments pam on pam.id=f.gringotts_payment_id  and pam.status=2 and f.mig_state='migrated'
    left join 
        order_management_systems_evolve.Plans p 
        on p.id=f.Customer_plan_id
),
        
        
filter as 
  ( select distinct * from final_2 )
select f.*,Cgst_percentage,Igst_percentage,Sgst_percentage,(GETDATE()+ interval '330 minutes') as Ledger_updated_date from filter f left join tax_rates tr
on f.customer_plan_id=tr.plan_id
 
 