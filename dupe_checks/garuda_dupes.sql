WITH
constraints_dupes AS (
  SELECT 'constraints' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.constraints
  ) WHERE rnk > 1
),

deprecated_service_activities_dupes AS (
  SELECT 'deprecated_service_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.deprecated_service_activities
  ) WHERE rnk > 1
),

deprecated_service_activity_visit_join_dupes AS (
  SELECT 'deprecated_service_activity_visit_join' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM logistic_system_garuda_evolve.deprecated_service_activity_visit_join
  ) WHERE rnk > 1
),

enrichment_points_dupes AS (
  SELECT 'enrichment_points' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.enrichment_points
  ) WHERE rnk > 1
),

events_dupes AS (
  SELECT 'events' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.events
  ) WHERE rnk > 1
),

freeze_logistics_plan_cron_job_logs_dupes AS (
  SELECT 'freeze_logistics_plan_cron_job_logs' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.freeze_logistics_plan_cron_job_logs
  ) WHERE rnk > 1
),

fulfillment_proof_uploads_dupes AS (
  SELECT 'fulfillment_proof_uploads' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM logistic_system_garuda_evolve.fulfillment_proof_uploads
  ) WHERE rnk > 1
),

fulfilment_centers_dupes AS (
  SELECT 'fulfilment_centers' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.fulfilment_centers
  ) WHERE rnk > 1
),

intugine_gps_devices_dupes AS (
  SELECT 'intugine_gps_devices' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM logistic_system_garuda_evolve.intugine_gps_devices
  ) WHERE rnk > 1
),

locations_dupes AS (
  SELECT 'locations' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.locations
  ) WHERE rnk > 1
),

logistics_plans_dupes AS (
  SELECT 'logistics_plans' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.logistics_plans
  ) WHERE rnk > 1
),

logistics_zones_dupes AS (
  SELECT 'logistics_zones' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.logistics_zones
  ) WHERE rnk > 1
),

packages_dupes AS (
  SELECT 'packages' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.packages
  ) WHERE rnk > 1
),

personnel_dupes AS (
  SELECT 'personnel' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.personnel
  ) WHERE rnk > 1
),

pincodes_dupes AS (
  SELECT 'pincodes' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.pincodes
  ) WHERE rnk > 1
),

service_activities_dupes AS (
  SELECT 'service_activities' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.service_activities
  ) WHERE rnk > 1
),

service_activity_visit_join_dupes AS (
  SELECT 'service_activity_visit_join' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM logistic_system_garuda_evolve.service_activity_visit_join
  ) WHERE rnk > 1
),

sfd_updation_requests_dupes AS (
  SELECT 'sfd_updation_requests' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.sfd_updation_requests
  ) WHERE rnk > 1
),

shifts_dupes AS (
  SELECT 'shifts' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.shifts
  ) WHERE rnk > 1
),

shipment_visit_join_dupes AS (
  SELECT 'shipment_visit_join' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         NULL::TIMESTAMP AS first_dupe_at, NULL::TIMESTAMP AS last_dupe_at
  FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY id ORDER BY id) AS rnk
    FROM logistic_system_garuda_evolve.shipment_visit_join
  ) WHERE rnk > 1
),

shipments_dupes AS (
  SELECT 'shipments' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.shipments
  ) WHERE rnk > 1
),

side_effects_dupes AS (
  SELECT 'side_effects' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.side_effects
  ) WHERE rnk > 1
),

state_transitions_dupes AS (
  SELECT 'state_transitions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.state_transitions
  ) WHERE rnk > 1
),

transportation_units_dupes AS (
  SELECT 'transportation_units' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.transportation_units
  ) WHERE rnk > 1
),

trip_capacity_transactions_dupes AS (
  SELECT 'trip_capacity_transactions' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.trip_capacity_transactions
  ) WHERE rnk > 1
),

trips_dupes AS (
  SELECT 'trips' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.trips
  ) WHERE rnk > 1
),

user_action_properties_dupes AS (
  SELECT 'user_action_properties' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.user_action_properties
  ) WHERE rnk > 1
),

users_dupes AS (
  SELECT 'users' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.users
  ) WHERE rnk > 1
),

vehicle_models_dupes AS (
  SELECT 'vehicle_models' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.vehicle_models
  ) WHERE rnk > 1
),

vehicles_dupes AS (
  SELECT 'vehicles' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.vehicles
  ) WHERE rnk > 1
),

visits_dupes AS (
  SELECT 'visits' AS table_name, COUNT(DISTINCT id) AS duplicate_ids,
         MIN(created_at) AS first_dupe_at, MAX(created_at) AS last_dupe_at
  FROM (
    SELECT id, created_at, ROW_NUMBER() OVER (PARTITION BY id ORDER BY created_at) AS rnk
    FROM logistic_system_garuda_evolve.visits
  ) WHERE rnk > 1
)

SELECT * FROM constraints_dupes
UNION ALL SELECT * FROM deprecated_service_activities_dupes
UNION ALL SELECT * FROM deprecated_service_activity_visit_join_dupes
UNION ALL SELECT * FROM enrichment_points_dupes
UNION ALL SELECT * FROM events_dupes
UNION ALL SELECT * FROM freeze_logistics_plan_cron_job_logs_dupes
UNION ALL SELECT * FROM fulfillment_proof_uploads_dupes
UNION ALL SELECT * FROM fulfilment_centers_dupes
UNION ALL SELECT * FROM intugine_gps_devices_dupes
UNION ALL SELECT * FROM locations_dupes
UNION ALL SELECT * FROM logistics_plans_dupes
UNION ALL SELECT * FROM logistics_zones_dupes
UNION ALL SELECT * FROM packages_dupes
UNION ALL SELECT * FROM personnel_dupes
UNION ALL SELECT * FROM pincodes_dupes
UNION ALL SELECT * FROM service_activities_dupes
UNION ALL SELECT * FROM service_activity_visit_join_dupes
UNION ALL SELECT * FROM sfd_updation_requests_dupes
UNION ALL SELECT * FROM shifts_dupes
UNION ALL SELECT * FROM shipment_visit_join_dupes
UNION ALL SELECT * FROM shipments_dupes
UNION ALL SELECT * FROM side_effects_dupes
UNION ALL SELECT * FROM state_transitions_dupes
UNION ALL SELECT * FROM transportation_units_dupes
UNION ALL SELECT * FROM trip_capacity_transactions_dupes
UNION ALL SELECT * FROM trips_dupes
UNION ALL SELECT * FROM user_action_properties_dupes
UNION ALL SELECT * FROM users_dupes
UNION ALL SELECT * FROM vehicle_models_dupes
UNION ALL SELECT * FROM vehicles_dupes
UNION ALL SELECT * FROM visits_dupes

ORDER BY duplicate_ids DESC
