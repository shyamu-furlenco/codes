WITH
audit_logs_dupes AS (
  SELECT 'audit_logs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.audit_logs
  ) WHERE rnk > 1
),

catalog_product_creation_request_composition_catalog_products_dupes AS (
  SELECT 'catalog_product_creation_request_composition_catalog_products' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.catalog_product_creation_request_composition_catalog_products
  ) WHERE rnk > 1
),

catalog_product_creation_requests_dupes AS (
  SELECT 'catalog_product_creation_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.catalog_product_creation_requests
  ) WHERE rnk > 1
),

equivalent_skus_dupes AS (
  SELECT 'equivalent_skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.equivalent_skus
  ) WHERE rnk > 1
),

estimated_delivery_lead_times_dupes AS (
  SELECT 'estimated_delivery_lead_times' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.estimated_delivery_lead_times
  ) WHERE rnk > 1
),

estimated_dispatch_lead_times_dupes AS (
  SELECT 'estimated_dispatch_lead_times' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.estimated_dispatch_lead_times
  ) WHERE rnk > 1
),

events_dupes AS (
  SELECT 'events' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.events
  ) WHERE rnk > 1
),

fc_configuration_for_catalog_items_dupes AS (
  SELECT 'fc_configuration_for_catalog_items' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.fc_configuration_for_catalog_items
  ) WHERE rnk > 1
),

fc_configuration_for_pincodes_dupes AS (
  SELECT 'fc_configuration_for_pincodes' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.fc_configuration_for_pincodes
  ) WHERE rnk > 1
),

fulfilment_centres_dupes AS (
  SELECT 'fulfilment_centres' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.fulfilment_centres
  ) WHERE rnk > 1
),

logistics_plan_messages_dupes AS (
  SELECT 'logistics_plan_messages' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.logistics_plan_messages
  ) WHERE rnk > 1
),

p360_item_master_dupes AS (
  SELECT 'p360_item_master' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.p360_item_master
  ) WHERE rnk > 1
),

p360_sku_package_dimensions_dupes AS (
  SELECT 'p360_sku_package_dimensions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.p360_sku_package_dimensions
  ) WHERE rnk > 1
),

p360_stock_sync_executions_dupes AS (
  SELECT 'p360_stock_sync_executions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.p360_stock_sync_executions
  ) WHERE rnk > 1
),

packages_dupes AS (
  SELECT 'packages' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.packages
  ) WHERE rnk > 1
),

service_activities_dupes AS (
  SELECT 'service_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.service_activities
  ) WHERE rnk > 1
),

shipment_packages_dupes AS (
  SELECT 'shipment_packages' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.shipment_packages
  ) WHERE rnk > 1
),

shipments_dupes AS (
  SELECT 'shipments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.shipments
  ) WHERE rnk > 1
),

side_effects_dupes AS (
  SELECT 'side_effects' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.side_effects
  ) WHERE rnk > 1
),

sku_availability_master_dupes AS (
  SELECT 'sku_availability_master' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.sku_availability_master
  ) WHERE rnk > 1
),

sku_availability_master_processing_batches_dupes AS (
  SELECT 'sku_availability_master_processing_batches' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.sku_availability_master_processing_batches
  ) WHERE rnk > 1
),

sku_commitment_configuration_dupes AS (
  SELECT 'sku_commitment_configuration' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.sku_commitment_configuration
  ) WHERE rnk > 1
),

sku_composition_units_dupes AS (
  SELECT 'sku_composition_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.sku_composition_units
  ) WHERE rnk > 1
),

skus_dupes AS (
  SELECT 'skus' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.skus
  ) WHERE rnk > 1
),

state_transitions_dupes AS (
  SELECT 'state_transitions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.state_transitions
  ) WHERE rnk > 1
),

stock_commitments_dupes AS (
  SELECT 'stock_commitments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.stock_commitments
  ) WHERE rnk > 1
),

stock_commitments_changelog_dupes AS (
  SELECT 'stock_commitments_changelog' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.stock_commitments_changelog
  ) WHERE rnk > 1
),

stock_on_hand_dupes AS (
  SELECT 'stock_on_hand' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.stock_on_hand
  ) WHERE rnk > 1
),

stock_on_hand_update_requests_dupes AS (
  SELECT 'stock_on_hand_update_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.stock_on_hand_update_requests
  ) WHERE rnk > 1
),

trips_dupes AS (
  SELECT 'trips' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM wmsl_evolve.trips
  ) WHERE rnk > 1
),

visits_dupes AS (
  SELECT 'visits' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM wmsl_evolve.visits
  ) WHERE rnk > 1
)

SELECT * FROM audit_logs_dupes
UNION ALL SELECT * FROM catalog_product_creation_request_composition_catalog_products_dupes
UNION ALL SELECT * FROM catalog_product_creation_requests_dupes
UNION ALL SELECT * FROM equivalent_skus_dupes
UNION ALL SELECT * FROM estimated_delivery_lead_times_dupes
UNION ALL SELECT * FROM estimated_dispatch_lead_times_dupes
UNION ALL SELECT * FROM events_dupes
UNION ALL SELECT * FROM fc_configuration_for_catalog_items_dupes
UNION ALL SELECT * FROM fc_configuration_for_pincodes_dupes
UNION ALL SELECT * FROM fulfilment_centres_dupes
UNION ALL SELECT * FROM logistics_plan_messages_dupes
UNION ALL SELECT * FROM p360_item_master_dupes
UNION ALL SELECT * FROM p360_sku_package_dimensions_dupes
UNION ALL SELECT * FROM p360_stock_sync_executions_dupes
UNION ALL SELECT * FROM packages_dupes
UNION ALL SELECT * FROM service_activities_dupes
UNION ALL SELECT * FROM shipment_packages_dupes
UNION ALL SELECT * FROM shipments_dupes
UNION ALL SELECT * FROM side_effects_dupes
UNION ALL SELECT * FROM sku_availability_master_dupes
UNION ALL SELECT * FROM sku_availability_master_processing_batches_dupes
UNION ALL SELECT * FROM sku_commitment_configuration_dupes
UNION ALL SELECT * FROM sku_composition_units_dupes
UNION ALL SELECT * FROM skus_dupes
UNION ALL SELECT * FROM state_transitions_dupes
UNION ALL SELECT * FROM stock_commitments_dupes
UNION ALL SELECT * FROM stock_commitments_changelog_dupes
UNION ALL SELECT * FROM stock_on_hand_dupes
UNION ALL SELECT * FROM stock_on_hand_update_requests_dupes
UNION ALL SELECT * FROM trips_dupes
UNION ALL SELECT * FROM visits_dupes

ORDER BY duplicate_ids DESC
