CREATE OR REPLACE PROCEDURE assets_with_customers_snapshot_monthly()
LANGUAGE plpgsql
AS $$
DECLARE
  full_table_name TEXT;
  sql_statement VARCHAR(MAX);
BEGIN
  -- Step 1: Generate dynamic table name
  SELECT 'analytics.assets_with_customers_' || trim(to_char(getdate() + interval '330 minutes', 'Month')) || '1_' ||
  to_char(getdate() + interval '330 minutes', 'YYYY')
  INTO full_table_name;

  -- Step 2: Build CREATE TABLE AS string (single quotes escaped by doubling)
  sql_statement := 'CREATE TABLE ' || full_table_name || ' AS
    with base as (
      select
        i.id as item_id, i.name as item_name, i.state, i.order_id, i.bundle_id,
        i.composite_item_id,
        json_extract_path_text(i.user_details,''displayId'') as fur_id,
        date(i.tenure_start_date + interval ''330 minutes'') as tenure_start_date,
        date(i.tenure_end_date   + interval ''330 minutes'') as tenure_end_date,
        date(i.delivery_date     + interval ''330 minutes'') as delivery_date,
        i.tenure_in_months, sa.city, ''item'' as item_attachment, i.vertical, i.plan_id
      from order_management_systems_evolve.items i
      left join order_management_systems_evolve.Snapshotted_Addresses SA
        on i.Snapshotted_Delivery_Address_ID = sa.id
      where i.state not in (
        ''DELIVERY_SCHEDULED'',''CANCELLED'',''PICKED_UP'',''AWAITING_STOCK'',
        ''OUT_FOR_DELIVERY'',''CREATED'',''DELIVERY_TO_BE_SCHEDULED'')
        and date(delivery_date + interval ''330 minutes'') <=
          date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date
    ),
    attachment as (
      select
        a.id as item_id, a.name as item_name, a.state, a.order_id,
        0 as bundle_id, a.composite_item_id,
        json_extract_path_text(a.user_details,''displayId'') as fur_id,
        date(a.tenure_start_date  + interval ''330 minutes'') as tenure_start_date,
        date(a.tenure_end_date    + interval ''330 minutes'') as tenure_end_date,
        date(a.Fulfillment_Date   + interval ''330 minutes'') as delivery_date,
        a.tenure_in_months, sa.city, ''Attachment'' as item_attachment, a.vertical,
        null as plan_id
      from order_management_systems_evolve.Attachments a
      left join order_management_systems_evolve.Snapshotted_Addresses SA
        on a.Snapshotted_Delivery_Address_ID = sa.id
      where a.state not in (
        ''CANCELLED'',''PICKED_UP'',''OUT_FOR_DELIVERY'',''CREATED'',
        ''DELIVERY_TO_BE_SCHEDULED'',''DELIVERY_SCHEDULED'')
        and date(a.Fulfillment_Date + interval ''330 minutes'') <=
          date_trunc(''month'',(current_timestamp + interval ''330 minutes''))::date
    )
    select a.*, p.name
    from (select * from base union select * from attachment) a
    left join order_management_systems_evolve.plans p on a.plan_id = p.id
    ;';

  -- Step 3: Execute
  EXECUTE sql_statement;
END;
$$;

CALL assets_with_customers_snapshot_monthly();
