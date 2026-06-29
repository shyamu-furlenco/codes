WITH
active_alfred_subscriptions_dupes AS (
  SELECT 'active_alfred_subscriptions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.active_alfred_subscriptions
  ) WHERE rnk > 1
),

asset_dupes AS (
  SELECT 'asset' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.asset
  ) WHERE rnk > 1
),

asset_accessories_dupes AS (
  SELECT 'asset_accessories' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_accessories
  ) WHERE rnk > 1
),

asset_base_prices_dupes AS (
  SELECT 'asset_base_prices' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.asset_base_prices
  ) WHERE rnk > 1
),

asset_bins_dupes AS (
  SELECT 'asset_bins' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_bins
  ) WHERE rnk > 1
),

asset_component_map_dupes AS (
  SELECT 'asset_component_map' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.asset_component_map
  ) WHERE rnk > 1
),

asset_component_map_audit_log_dupes AS (
  SELECT 'asset_component_map_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.asset_component_map_audit_log
  ) WHERE rnk > 1
),

asset_field_values_dupes AS (
  SELECT 'asset_field_values' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_field_values
  ) WHERE rnk > 1
),

asset_fixed_barcode_dupes AS (
  SELECT 'asset_fixed_barcode' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_fixed_barcode
  ) WHERE rnk > 1
),

asset_movement_dupes AS (
  SELECT 'asset_movement' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.asset_movement
  ) WHERE rnk > 1
),

asset_movement_inventory_units_dupes AS (
  SELECT 'asset_movement_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_movement_inventory_units
  ) WHERE rnk > 1
),

asset_owners_dupes AS (
  SELECT 'asset_owners' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.asset_owners
  ) WHERE rnk > 1
),

audit_logs_dupes AS (
  SELECT 'audit_logs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.audit_logs
  ) WHERE rnk > 1
),

bin_containers_dupes AS (
  SELECT 'bin_containers' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.bin_containers
  ) WHERE rnk > 1
),

bstn_dupes AS (
  SELECT 'bstn' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.bstn
  ) WHERE rnk > 1
),

bstn_bundles_dupes AS (
  SELECT 'bstn_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.bstn_bundles
  ) WHERE rnk > 1
),

bstn_fulfillment_configuration_dupes AS (
  SELECT 'bstn_fulfillment_configuration' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.bstn_fulfillment_configuration
  ) WHERE rnk > 1
),

bstn_inventories_dupes AS (
  SELECT 'bstn_inventories' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.bstn_inventories
  ) WHERE rnk > 1
),

bstn_outgoing_goods_dupes AS (
  SELECT 'bstn_outgoing_goods' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.bstn_outgoing_goods
  ) WHERE rnk > 1
),

category_attributes_dupes AS (
  SELECT 'category_attributes' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.category_attributes
  ) WHERE rnk > 1
),

city_tin_map_dupes AS (
  SELECT 'city_tin_map' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.city_tin_map
  ) WHERE rnk > 1
),

cost_components_dupes AS (
  SELECT 'cost_components' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.cost_components
  ) WHERE rnk > 1
),

customer_activities_dupes AS (
  SELECT 'customer_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.customer_activities
  ) WHERE rnk > 1
),

customer_product_inventory_bundles_dupes AS (
  SELECT 'customer_product_inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.customer_product_inventory_bundles
  ) WHERE rnk > 1
),

customer_product_inventory_units_dupes AS (
  SELECT 'customer_product_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.customer_product_inventory_units
  ) WHERE rnk > 1
),

customer_products_dupes AS (
  SELECT 'customer_products' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.customer_products
  ) WHERE rnk > 1
),

customer_products_audit_log_dupes AS (
  SELECT 'customer_products_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.customer_products_audit_log
  ) WHERE rnk > 1
),

cycle_count_dupes AS (
  SELECT 'cycle_count' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.cycle_count
  ) WHERE rnk > 1
),

cycle_count_inventory_units_dupes AS (
  SELECT 'cycle_count_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.cycle_count_inventory_units
  ) WHERE rnk > 1
),

cycle_count_item_dupes AS (
  SELECT 'cycle_count_item' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.cycle_count_item
  ) WHERE rnk > 1
),

cycle_count_shred_dupes AS (
  SELECT 'cycle_count_shred' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.cycle_count_shred
  ) WHERE rnk > 1
),

delivery_addresses_dupes AS (
  SELECT 'delivery_addresses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.delivery_addresses
  ) WHERE rnk > 1
),

delivery_challan_dupes AS (
  SELECT 'delivery_challan' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.delivery_challan
  ) WHERE rnk > 1
),

delivery_challan2_dupes AS (
  SELECT 'delivery_challan2' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.delivery_challan2
  ) WHERE rnk > 1
),

delivery_challan_inventory_bundles_dupes AS (
  SELECT 'delivery_challan_inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.delivery_challan_inventory_bundles
  ) WHERE rnk > 1
),

delivery_challan_inventory_units_dupes AS (
  SELECT 'delivery_challan_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.delivery_challan_inventory_units
  ) WHERE rnk > 1
),

demand_dupes AS (
  SELECT 'demand' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.demand
  ) WHERE rnk > 1
),

demand_snapshots_dupes AS (
  SELECT 'demand_snapshots' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.demand_snapshots
  ) WHERE rnk > 1
),

dispatch_issues_dupes AS (
  SELECT 'dispatch_issues' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.dispatch_issues
  ) WHERE rnk > 1
),

diy_replacement_issues_dupes AS (
  SELECT 'diy_replacement_issues' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.diy_replacement_issues
  ) WHERE rnk > 1
),

diy_replacement_media_urls_dupes AS (
  SELECT 'diy_replacement_media_urls' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.diy_replacement_media_urls
  ) WHERE rnk > 1
),

diy_replacement_request_subscription_skus_dupes AS (
  SELECT 'diy_replacement_request_subscription_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.diy_replacement_request_subscription_skus
  ) WHERE rnk > 1
),

diy_replacement_requests_dupes AS (
  SELECT 'diy_replacement_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.diy_replacement_requests
  ) WHERE rnk > 1
),

diy_replacement_responses_dupes AS (
  SELECT 'diy_replacement_responses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.diy_replacement_responses
  ) WHERE rnk > 1
),

fleets_dupes AS (
  SELECT 'fleets' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.fleets
  ) WHERE rnk > 1
),

goods_receipt_bundles_dupes AS (
  SELECT 'goods_receipt_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.goods_receipt_bundles
  ) WHERE rnk > 1
),

goods_receipt_incoming_goods_dupes AS (
  SELECT 'goods_receipt_incoming_goods' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.goods_receipt_incoming_goods
  ) WHERE rnk > 1
),

goods_receipts_dupes AS (
  SELECT 'goods_receipts' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.goods_receipts
  ) WHERE rnk > 1
),

goods_receipts_invoice_dupes AS (
  SELECT 'goods_receipts_invoice' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.goods_receipts_invoice
  ) WHERE rnk > 1
),

goods_receipts_tally_dupes AS (
  SELECT 'goods_receipts_tally' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.goods_receipts_tally
  ) WHERE rnk > 1
),

groot_data_dupes AS (
  SELECT 'groot_data' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.groot_data
  ) WHERE rnk > 1
),

gst_rates_dupes AS (
  SELECT 'gst_rates' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.gst_rates
  ) WHERE rnk > 1
),

instructions_dupes AS (
  SELECT 'instructions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.instructions
  ) WHERE rnk > 1
),

intutrack_gps_devices_dupes AS (
  SELECT 'intutrack_gps_devices' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.intutrack_gps_devices
  ) WHERE rnk > 1
),

inventory_bundles_dupes AS (
  SELECT 'inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.inventory_bundles
  ) WHERE rnk > 1
),

inventory_rejuvenation_dupes AS (
  SELECT 'inventory_rejuvenation' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.inventory_rejuvenation
  ) WHERE rnk > 1
),

inventory_resolution_dupes AS (
  SELECT 'inventory_resolution' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.inventory_resolution
  ) WHERE rnk > 1
),

inventory_unit_allocation_lock_dupes AS (
  SELECT 'inventory_unit_allocation_lock' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.inventory_unit_allocation_lock
  ) WHERE rnk > 1
),

inventory_unit_attribute_value_dupes AS (
  SELECT 'inventory_unit_attribute_value' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.inventory_unit_attribute_value
  ) WHERE rnk > 1
),

inventory_unit_identifier_sequence_dupes AS (
  SELECT 'inventory_unit_identifier_sequence' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.inventory_unit_identifier_sequence
  ) WHERE rnk > 1
),

inventory_units_dupes AS (
  SELECT 'inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.inventory_units
  ) WHERE rnk > 1
),

liquidation_order_cost_components_dupes AS (
  SELECT 'liquidation_order_cost_components' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.liquidation_order_cost_components
  ) WHERE rnk > 1
),

liquidation_order_inventory_bundles_dupes AS (
  SELECT 'liquidation_order_inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.liquidation_order_inventory_bundles
  ) WHERE rnk > 1
),

liquidation_order_inventory_units_dupes AS (
  SELECT 'liquidation_order_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.liquidation_order_inventory_units
  ) WHERE rnk > 1
),

liquidation_order_sku_cost_infos_dupes AS (
  SELECT 'liquidation_order_sku_cost_infos' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.liquidation_order_sku_cost_infos
  ) WHERE rnk > 1
),

liquidation_orders_dupes AS (
  SELECT 'liquidation_orders' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.liquidation_orders
  ) WHERE rnk > 1
),

miscellaneous_bin_container_dupes AS (
  SELECT 'miscellaneous_bin_container' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.miscellaneous_bin_container
  ) WHERE rnk > 1
),

notes_dupes AS (
  SELECT 'notes' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.notes
  ) WHERE rnk > 1
),

odoo_repair_order_batches_dupes AS (
  SELECT 'odoo_repair_order_batches' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.odoo_repair_order_batches
  ) WHERE rnk > 1
),

odoo_repair_order_inventory_units_dupes AS (
  SELECT 'odoo_repair_order_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.odoo_repair_order_inventory_units
  ) WHERE rnk > 1
),

off_site_locations_dupes AS (
  SELECT 'off_site_locations' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.off_site_locations
  ) WHERE rnk > 1
),

off_site_shipment_inventory_bundles_dupes AS (
  SELECT 'off_site_shipment_inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.off_site_shipment_inventory_bundles
  ) WHERE rnk > 1
),

off_site_shipment_inventory_units_dupes AS (
  SELECT 'off_site_shipment_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.off_site_shipment_inventory_units
  ) WHERE rnk > 1
),

off_site_shipments_dupes AS (
  SELECT 'off_site_shipments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.off_site_shipments
  ) WHERE rnk > 1
),

offline_deliveries_dupes AS (
  SELECT 'offline_deliveries' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.offline_deliveries
  ) WHERE rnk > 1
),

p360_inventory_units_dupes AS (
  SELECT 'p360_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.p360_inventory_units
  ) WHERE rnk > 1
),

p360_movement_history_dupes AS (
  SELECT 'p360_movement_history' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.p360_movement_history
  ) WHERE rnk > 1
),

partial_shipment_stock_dupes AS (
  SELECT 'partial_shipment_stock' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.partial_shipment_stock
  ) WHERE rnk > 1
),

payment_terms_dupes AS (
  SELECT 'payment_terms' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.payment_terms
  ) WHERE rnk > 1
),

personnel_updates_audit_dupes AS (
  SELECT 'personnel_updates_audit' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.personnel_updates_audit
  ) WHERE rnk > 1
),

personnels_dupes AS (
  SELECT 'personnels' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.personnels
  ) WHERE rnk > 1
),

pickup_challan_skus_dupes AS (
  SELECT 'pickup_challan_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.pickup_challan_skus
  ) WHERE rnk > 1
),

pickup_challans_dupes AS (
  SELECT 'pickup_challans' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.pickup_challans
  ) WHERE rnk > 1
),

present_iu_ids_dupes AS (
  SELECT 'present_iu_ids' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.present_iu_ids
  ) WHERE rnk > 1
),

product_sku_map_dupes AS (
  SELECT 'product_sku_map' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.product_sku_map
  ) WHERE rnk > 1
),

products_dupes AS (
  SELECT 'products' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.products
  ) WHERE rnk > 1
),

purchase_order_assets_dupes AS (
  SELECT 'purchase_order_assets' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_assets
  ) WHERE rnk > 1
),

purchase_order_price_config_dupes AS (
  SELECT 'purchase_order_price_config' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_price_config
  ) WHERE rnk > 1
),

purchase_order_price_config_audit_log_dupes AS (
  SELECT 'purchase_order_price_config_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_price_config_audit_log
  ) WHERE rnk > 1
),

purchase_order_schedule_dupes AS (
  SELECT 'purchase_order_schedule' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_schedule
  ) WHERE rnk > 1
),

purchase_order_schedule_asset_dupes AS (
  SELECT 'purchase_order_schedule_asset' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_schedule_asset
  ) WHERE rnk > 1
),

purchase_order_schedule_asset_audit_log_dupes AS (
  SELECT 'purchase_order_schedule_asset_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_schedule_asset_audit_log
  ) WHERE rnk > 1
),

purchase_order_schedule_audit_log_dupes AS (
  SELECT 'purchase_order_schedule_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_order_schedule_audit_log
  ) WHERE rnk > 1
),

purchase_orders_dupes AS (
  SELECT 'purchase_orders' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.purchase_orders
  ) WHERE rnk > 1
),

quick_look_audit_dupes AS (
  SELECT 'quick_look_audit' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.quick_look_audit
  ) WHERE rnk > 1
),

refurb_demand_report_upload_metadata_dupes AS (
  SELECT 'refurb_demand_report_upload_metadata' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.refurb_demand_report_upload_metadata
  ) WHERE rnk > 1
),

refurb_inventory_bundles_dupes AS (
  SELECT 'refurb_inventory_bundles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.refurb_inventory_bundles
  ) WHERE rnk > 1
),

refurb_inventory_unit_dupes AS (
  SELECT 'refurb_inventory_unit' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.refurb_inventory_unit
  ) WHERE rnk > 1
),

refurb_jobs_dupes AS (
  SELECT 'refurb_jobs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.refurb_jobs
  ) WHERE rnk > 1
),

refurb_severity_levels_dupes AS (
  SELECT 'refurb_severity_levels' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.refurb_severity_levels
  ) WHERE rnk > 1
),

refurb_target_dupes AS (
  SELECT 'refurb_target' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.refurb_target
  ) WHERE rnk > 1
),

refurb_target_month_dupes AS (
  SELECT 'refurb_target_month' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.refurb_target_month
  ) WHERE rnk > 1
),

required_iu_ids_dupes AS (
  SELECT 'required_iu_ids' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.required_iu_ids
  ) WHERE rnk > 1
),

segregation_barcode_requests_dupes AS (
  SELECT 'segregation_barcode_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_barcode_requests
  ) WHERE rnk > 1
),

segregation_component_group_sku_mappings_dupes AS (
  SELECT 'segregation_component_group_sku_mappings' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_component_group_sku_mappings
  ) WHERE rnk > 1
),

segregation_component_groups_dupes AS (
  SELECT 'segregation_component_groups' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_component_groups
  ) WHERE rnk > 1
),

segregation_issues_dupes AS (
  SELECT 'segregation_issues' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_issues
  ) WHERE rnk > 1
),

segregation_job_cards_dupes AS (
  SELECT 'segregation_job_cards' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_job_cards
  ) WHERE rnk > 1
),

segregation_responses_dupes AS (
  SELECT 'segregation_responses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.segregation_responses
  ) WHERE rnk > 1
),

segregation_skus_dupes AS (
  SELECT 'segregation_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.segregation_skus
  ) WHERE rnk > 1
),

service_activities_dupes AS (
  SELECT 'service_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.service_activities
  ) WHERE rnk > 1
),

shipment_packages_dupes AS (
  SELECT 'shipment_packages' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.shipment_packages
  ) WHERE rnk > 1
),

shipments_dupes AS (
  SELECT 'shipments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.shipments
  ) WHERE rnk > 1
),

sku_attribute_map_dupes AS (
  SELECT 'sku_attribute_map' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.sku_attribute_map
  ) WHERE rnk > 1
),

sku_attribute_map_audit_log_dupes AS (
  SELECT 'sku_attribute_map_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.sku_attribute_map_audit_log
  ) WHERE rnk > 1
),

sku_attribute_value_dupes AS (
  SELECT 'sku_attribute_value' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.sku_attribute_value
  ) WHERE rnk > 1
),

sku_groups_dupes AS (
  SELECT 'sku_groups' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.sku_groups
  ) WHERE rnk > 1
),

sku_groups_audit_log_dupes AS (
  SELECT 'sku_groups_audit_log' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.sku_groups_audit_log
  ) WHERE rnk > 1
),

sku_requirements_dupes AS (
  SELECT 'sku_requirements' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.sku_requirements
  ) WHERE rnk > 1
),

stock_commitments_dupes AS (
  SELECT 'stock_commitments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.stock_commitments
  ) WHERE rnk > 1
),

stock_on_hand_bin_configs_dupes AS (
  SELECT 'stock_on_hand_bin_configs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.stock_on_hand_bin_configs
  ) WHERE rnk > 1
),

stock_on_hand_update_requests_dupes AS (
  SELECT 'stock_on_hand_update_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.stock_on_hand_update_requests
  ) WHERE rnk > 1
),

subscription_delivered_skus_dupes AS (
  SELECT 'subscription_delivered_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.subscription_delivered_skus
  ) WHERE rnk > 1
),

subscription_picked_skus_dupes AS (
  SELECT 'subscription_picked_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.subscription_picked_skus
  ) WHERE rnk > 1
),

supply_dupes AS (
  SELECT 'supply' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.supply
  ) WHERE rnk > 1
),

torus_activities_dupes AS (
  SELECT 'torus_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.torus_activities
  ) WHERE rnk > 1
),

torus_customer_addresses_dupes AS (
  SELECT 'torus_customer_addresses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.torus_customer_addresses
  ) WHERE rnk > 1
),

torus_delivery_address_dupes AS (
  SELECT 'torus_delivery_address' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.torus_delivery_address
  ) WHERE rnk > 1
),

torus_inventory_units_dupes AS (
  SELECT 'torus_inventory_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.torus_inventory_units
  ) WHERE rnk > 1
),

trip_inventory_without_barcode_dupes AS (
  SELECT 'trip_inventory_without_barcode' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.trip_inventory_without_barcode
  ) WHERE rnk > 1
),

trips_dupes AS (
  SELECT 'trips' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.trips
  ) WHERE rnk > 1
),

truck_models_dupes AS (
  SELECT 'truck_models' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.truck_models
  ) WHERE rnk > 1
),

trucks_dupes AS (
  SELECT 'trucks' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.trucks
  ) WHERE rnk > 1
),

unlabeled_rgr_skus_dupes AS (
  SELECT 'unlabeled_rgr_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.unlabeled_rgr_skus
  ) WHERE rnk > 1
),

vendor_addresses_dupes AS (
  SELECT 'vendor_addresses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.vendor_addresses
  ) WHERE rnk > 1
),

vendor_bin_container_dupes AS (
  SELECT 'vendor_bin_container' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.vendor_bin_container
  ) WHERE rnk > 1
),

vendor_refurb_inventory_bundle_dupes AS (
  SELECT 'vendor_refurb_inventory_bundle' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.vendor_refurb_inventory_bundle
  ) WHERE rnk > 1
),

vendor_refurb_jobs_dupes AS (
  SELECT 'vendor_refurb_jobs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.vendor_refurb_jobs
  ) WHERE rnk > 1
),

vendor_refurbishment_dupes AS (
  SELECT 'vendor_refurbishment' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.vendor_refurbishment
  ) WHERE rnk > 1
),

vendors_dupes AS (
  SELECT 'vendors' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.vendors
  ) WHERE rnk > 1
),

visits_dupes AS (
  SELECT 'visits' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.visits
  ) WHERE rnk > 1
),

warehouse_receipt_assets_dupes AS (
  SELECT 'warehouse_receipt_assets' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.warehouse_receipt_assets
  ) WHERE rnk > 1
),

warehouse_receipts_dupes AS (
  SELECT 'warehouse_receipts' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wms_evolve.warehouse_receipts
  ) WHERE rnk > 1
),

warehouses_dupes AS (
  SELECT 'warehouses' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wms_evolve.warehouses
  ) WHERE rnk > 1
)

SELECT * FROM active_alfred_subscriptions_dupes
UNION ALL SELECT * FROM asset_dupes
UNION ALL SELECT * FROM asset_accessories_dupes
UNION ALL SELECT * FROM asset_base_prices_dupes
UNION ALL SELECT * FROM asset_bins_dupes
UNION ALL SELECT * FROM asset_component_map_dupes
UNION ALL SELECT * FROM asset_component_map_audit_log_dupes
UNION ALL SELECT * FROM asset_field_values_dupes
UNION ALL SELECT * FROM asset_fixed_barcode_dupes
UNION ALL SELECT * FROM asset_movement_dupes
UNION ALL SELECT * FROM asset_movement_inventory_units_dupes
UNION ALL SELECT * FROM asset_owners_dupes
UNION ALL SELECT * FROM audit_logs_dupes
UNION ALL SELECT * FROM bin_containers_dupes
UNION ALL SELECT * FROM bstn_dupes
UNION ALL SELECT * FROM bstn_bundles_dupes
UNION ALL SELECT * FROM bstn_fulfillment_configuration_dupes
UNION ALL SELECT * FROM bstn_inventories_dupes
UNION ALL SELECT * FROM bstn_outgoing_goods_dupes
UNION ALL SELECT * FROM category_attributes_dupes
UNION ALL SELECT * FROM city_tin_map_dupes
UNION ALL SELECT * FROM cost_components_dupes
UNION ALL SELECT * FROM customer_activities_dupes
UNION ALL SELECT * FROM customer_product_inventory_bundles_dupes
UNION ALL SELECT * FROM customer_product_inventory_units_dupes
UNION ALL SELECT * FROM customer_products_dupes
UNION ALL SELECT * FROM customer_products_audit_log_dupes
UNION ALL SELECT * FROM cycle_count_dupes
UNION ALL SELECT * FROM cycle_count_inventory_units_dupes
UNION ALL SELECT * FROM cycle_count_item_dupes
UNION ALL SELECT * FROM cycle_count_shred_dupes
UNION ALL SELECT * FROM delivery_addresses_dupes
UNION ALL SELECT * FROM delivery_challan_dupes
UNION ALL SELECT * FROM delivery_challan2_dupes
UNION ALL SELECT * FROM delivery_challan_inventory_bundles_dupes
UNION ALL SELECT * FROM delivery_challan_inventory_units_dupes
UNION ALL SELECT * FROM demand_dupes
UNION ALL SELECT * FROM demand_snapshots_dupes
UNION ALL SELECT * FROM dispatch_issues_dupes
UNION ALL SELECT * FROM diy_replacement_issues_dupes
UNION ALL SELECT * FROM diy_replacement_media_urls_dupes
UNION ALL SELECT * FROM diy_replacement_request_subscription_skus_dupes
UNION ALL SELECT * FROM diy_replacement_requests_dupes
UNION ALL SELECT * FROM diy_replacement_responses_dupes
UNION ALL SELECT * FROM fleets_dupes
UNION ALL SELECT * FROM goods_receipt_bundles_dupes
UNION ALL SELECT * FROM goods_receipt_incoming_goods_dupes
UNION ALL SELECT * FROM goods_receipts_dupes
UNION ALL SELECT * FROM goods_receipts_invoice_dupes
UNION ALL SELECT * FROM goods_receipts_tally_dupes
UNION ALL SELECT * FROM groot_data_dupes
UNION ALL SELECT * FROM gst_rates_dupes
UNION ALL SELECT * FROM instructions_dupes
UNION ALL SELECT * FROM intutrack_gps_devices_dupes
UNION ALL SELECT * FROM inventory_bundles_dupes
UNION ALL SELECT * FROM inventory_rejuvenation_dupes
UNION ALL SELECT * FROM inventory_resolution_dupes
UNION ALL SELECT * FROM inventory_unit_allocation_lock_dupes
UNION ALL SELECT * FROM inventory_unit_attribute_value_dupes
UNION ALL SELECT * FROM inventory_unit_identifier_sequence_dupes
UNION ALL SELECT * FROM inventory_units_dupes
UNION ALL SELECT * FROM liquidation_order_cost_components_dupes
UNION ALL SELECT * FROM liquidation_order_inventory_bundles_dupes
UNION ALL SELECT * FROM liquidation_order_inventory_units_dupes
UNION ALL SELECT * FROM liquidation_order_sku_cost_infos_dupes
UNION ALL SELECT * FROM liquidation_orders_dupes
UNION ALL SELECT * FROM miscellaneous_bin_container_dupes
UNION ALL SELECT * FROM notes_dupes
UNION ALL SELECT * FROM odoo_repair_order_batches_dupes
UNION ALL SELECT * FROM odoo_repair_order_inventory_units_dupes
UNION ALL SELECT * FROM off_site_locations_dupes
UNION ALL SELECT * FROM off_site_shipment_inventory_bundles_dupes
UNION ALL SELECT * FROM off_site_shipment_inventory_units_dupes
UNION ALL SELECT * FROM off_site_shipments_dupes
UNION ALL SELECT * FROM offline_deliveries_dupes
UNION ALL SELECT * FROM p360_inventory_units_dupes
UNION ALL SELECT * FROM p360_movement_history_dupes
UNION ALL SELECT * FROM partial_shipment_stock_dupes
UNION ALL SELECT * FROM payment_terms_dupes
UNION ALL SELECT * FROM personnel_updates_audit_dupes
UNION ALL SELECT * FROM personnels_dupes
UNION ALL SELECT * FROM pickup_challan_skus_dupes
UNION ALL SELECT * FROM pickup_challans_dupes
UNION ALL SELECT * FROM present_iu_ids_dupes
UNION ALL SELECT * FROM product_sku_map_dupes
UNION ALL SELECT * FROM products_dupes
UNION ALL SELECT * FROM purchase_order_assets_dupes
UNION ALL SELECT * FROM purchase_order_price_config_dupes
UNION ALL SELECT * FROM purchase_order_price_config_audit_log_dupes
UNION ALL SELECT * FROM purchase_order_schedule_dupes
UNION ALL SELECT * FROM purchase_order_schedule_asset_dupes
UNION ALL SELECT * FROM purchase_order_schedule_asset_audit_log_dupes
UNION ALL SELECT * FROM purchase_order_schedule_audit_log_dupes
UNION ALL SELECT * FROM purchase_orders_dupes
UNION ALL SELECT * FROM quick_look_audit_dupes
UNION ALL SELECT * FROM refurb_demand_report_upload_metadata_dupes
UNION ALL SELECT * FROM refurb_inventory_bundles_dupes
UNION ALL SELECT * FROM refurb_inventory_unit_dupes
UNION ALL SELECT * FROM refurb_jobs_dupes
UNION ALL SELECT * FROM refurb_severity_levels_dupes
UNION ALL SELECT * FROM refurb_target_dupes
UNION ALL SELECT * FROM refurb_target_month_dupes
UNION ALL SELECT * FROM required_iu_ids_dupes
UNION ALL SELECT * FROM segregation_barcode_requests_dupes
UNION ALL SELECT * FROM segregation_component_group_sku_mappings_dupes
UNION ALL SELECT * FROM segregation_component_groups_dupes
UNION ALL SELECT * FROM segregation_issues_dupes
UNION ALL SELECT * FROM segregation_job_cards_dupes
UNION ALL SELECT * FROM segregation_responses_dupes
UNION ALL SELECT * FROM segregation_skus_dupes
UNION ALL SELECT * FROM service_activities_dupes
UNION ALL SELECT * FROM shipment_packages_dupes
UNION ALL SELECT * FROM shipments_dupes
UNION ALL SELECT * FROM sku_attribute_map_dupes
UNION ALL SELECT * FROM sku_attribute_map_audit_log_dupes
UNION ALL SELECT * FROM sku_attribute_value_dupes
UNION ALL SELECT * FROM sku_groups_dupes
UNION ALL SELECT * FROM sku_groups_audit_log_dupes
UNION ALL SELECT * FROM sku_requirements_dupes
UNION ALL SELECT * FROM stock_commitments_dupes
UNION ALL SELECT * FROM stock_on_hand_bin_configs_dupes
UNION ALL SELECT * FROM stock_on_hand_update_requests_dupes
UNION ALL SELECT * FROM subscription_delivered_skus_dupes
UNION ALL SELECT * FROM subscription_picked_skus_dupes
UNION ALL SELECT * FROM supply_dupes
UNION ALL SELECT * FROM torus_activities_dupes
UNION ALL SELECT * FROM torus_customer_addresses_dupes
UNION ALL SELECT * FROM torus_delivery_address_dupes
UNION ALL SELECT * FROM torus_inventory_units_dupes
UNION ALL SELECT * FROM trip_inventory_without_barcode_dupes
UNION ALL SELECT * FROM trips_dupes
UNION ALL SELECT * FROM truck_models_dupes
UNION ALL SELECT * FROM trucks_dupes
UNION ALL SELECT * FROM unlabeled_rgr_skus_dupes
UNION ALL SELECT * FROM vendor_addresses_dupes
UNION ALL SELECT * FROM vendor_bin_container_dupes
UNION ALL SELECT * FROM vendor_refurb_inventory_bundle_dupes
UNION ALL SELECT * FROM vendor_refurb_jobs_dupes
UNION ALL SELECT * FROM vendor_refurbishment_dupes
UNION ALL SELECT * FROM vendors_dupes
UNION ALL SELECT * FROM visits_dupes
UNION ALL SELECT * FROM warehouse_receipt_assets_dupes
UNION ALL SELECT * FROM warehouse_receipts_dupes
UNION ALL SELECT * FROM warehouses_dupes

ORDER BY duplicate_ids DESC
