with renewal_transaction_gringotts as (
    SELECT
        rt.id as renewal_transaction_id,
        rt.vertical,
        rt.payment_id,
        rt.created_at,
        rt.user_id,
        rt.state,
        r.id AS renewal_id,
        r.type AS renewal_type,
        r.entity_type,
        r.entity_id,
        r.state AS renewal_state,
        r.cancellable_until,
        r.applicable_on,
        r.applied_on,
        r.payment_details AS renewal_payment_details,
        json_extract_path_text(r.payment_details,'payableAfterPaymentOffers','byCashPostTax')::float as post_tax_amount_from_renewal,
        json_extract_path_text(vas.payment_details,'payableAfterPaymentOffers','byCashPostTax')::float as vas_post_tax_amount_from_renewal,
        sum(json_extract_path_text(r.payment_details,'payableAfterPaymentOffers','byCashPostTax')::float) over(partition by rt.payment_id) as renewal_total_amount,
        sum(json_extract_path_text(vas.payment_details,'payableAfterPaymentOffers','byCashPostTax')::float) over(partition by rt.payment_id) as vas_total_amount,
        penalty_amount,
        r.tenure_in_months,
        r.created_at AS renewal_created_at,
        pay.amount,
        pay.status,
        (pay.created_at + interval '330 minutes') as payment_date,
        pay.customer_identifier,
        vas.id as vas_id
    FROM order_management_systems_evolve.renewal_transactions rt
             JOIN order_management_systems_evolve.renewals r
                  ON rt.id = r.renewal_transaction_id
             RIGHT JOIN (SELECT * FROM gringotts_evolve.Payments where status = 2 )as pay
                        ON pay.id = rt.payment_id
             LEFT JOIN (select * from order_management_systems_evolve.Value_Added_Services where state <> 'CANCELLED') as vas
                       ON vas.entity_id = r.entity_id and vas.entity_type = r.entity_type and rt.id = vas.user_action_id and vas.user_action_type = 'RENEWAL_TRANSACTION'
             LEFT JOIN (SELECT payment_id,
                               sum(json_extract_path_text(payment_details,'payableAfterPaymentOffers','byCashPostTax')::float) as penalty_amount FROM order_management_systems_evolve.Penalty GROUP BY ALL) as penalty
                       ON rt.payment_id = penalty.payment_id
    WHERE 1=1
      -- Optional parameterized filter
      and r.state not in ('CANCELLED')
   [[AND rt.payment_id = {{payment_id}}]]
   [[AND rt.user_id = {{user_Id}}]]
   [[AND LOWER(pay.customer_identifier) = LOWER({{fur_id}})]]
    )

   ,furbooks as (

SELECT
    accountable_entity_id, accountable_entity_type,
    json_extract_path_text(monetary_components,'postTaxAmount')::float as rr_post_tax_amount,
    start_date, end_date, external_reference_id, external_reference_type,
    COALESCE(
    CASE WHEN json_extract_path_text(monetary_components,'discounts','0','code') = 'NCEMI'
    THEN json_extract_path_text(monetary_components,'discounts','0','amount') END,
    CASE WHEN json_extract_path_text(monetary_components,'discounts','1','code') = 'NCEMI'
    THEN json_extract_path_text(monetary_components,'discounts','1','amount') END,
    CASE WHEN json_extract_path_text(monetary_components,'discounts','2','code') = 'NCEMI'
    THEN json_extract_path_text(monetary_components,'discounts','2','amount') END,
    CASE WHEN json_extract_path_text(monetary_components,'discounts','3','code') = 'NCEMI'
    THEN json_extract_path_text(monetary_components,'discounts','3','amount') END,
    CASE WHEN json_extract_path_text(monetary_components,'discounts','4','code') = 'NCEMI'
    THEN json_extract_path_text(monetary_components,'discounts','4','amount') END
    )::float as ncemi_amount
FROM furbooks_evolve.revenue_recognitions
WHERE 1=1
  AND accountable_entity_type in ('PLAN','VALUE_ADDED_SERVICE','ITEM','ATTACHMENT')
  AND state not in ('CANCELLED', 'INVALIDATED')
    )

select
    customer_identifier, rtg.user_id,
    payment_date,renewal_transaction_id, payment_id, renewal_id, entity_type, entity_id,
    rtg.tenure_in_months, vas_post_tax_amount_from_renewal, penalty_amount, amount as amount_from_gringotts,
    fb.start_date, fb.end_date, fb1.start_date as bundle_item_start_date, fb1.end_date as bundle_item_end_date,
    listagg(it.id,' || ') within group (order by it.id) as item_id, listagg(fb1.rr_post_tax_amount,' + ') as item_taxable_amount_from_bundle,
		COALESCE(listagg(it.name,' || '),listagg(itt.name,' || '))  as item_name
from renewal_transaction_gringotts as rtg
    LEFT JOIN furbooks as fb
ON rtg.renewal_id = fb.external_reference_id and external_reference_type = 'RENEWAL' and rtg.entity_type = fb.accountable_entity_type
    LEFT JOIN order_management_systems_evolve.items as it
    ON it.bundle_id = rtg.entity_id and rtg.entity_type = 'BUNDLE'
    LEFT JOIN furbooks as fb1
    ON it.id = fb1.accountable_entity_id and fb1.accountable_entity_type = 'ITEM' and fb1.external_reference_id = rtg.renewal_id and fb1.external_reference_type = 'RENEWAL'
    LEFT JOIN order_management_systems_evolve.items as itt
    ON itt.id = rtg.entity_id and rtg.entity_type = 'ITEM'
GROUP BY ALL
order by payment_date, entity_id



