WITH co AS (SELECT user_id, least(MIN(delivery_date), MIN(activation_date)) AS acq FROM furlenco_silver.order_management_systems_evolve.items
            WHERE vertical = 'FURLENCO_RENTAL' AND state <> 'CANCELLED' GROUP BY user_id
            HAVING least(MIN(delivery_date), MIN(activation_date)) >= '2026-07-01' AND least(MIN(delivery_date), MIN(activation_date)) <= '2026-11-30'),
mu AS (SELECT DISTINCT m.moengage_user_id, m.user_id, co.acq FROM furlenco_silver.moengage.moengage_users m JOIN co ON co.user_id = m.user_id)
SELECT mu.user_id, ev.event, datediff(to_date(from_utc_timestamp(ev.event_timestamp, 'Asia/Kolkata')), mu.acq) AS day_n,
       datediff(ev.export_day, mu.acq) AS avail_n, COUNT(*) AS n
FROM furlenco_silver.moengage.moengage_events ev JOIN mu ON mu.moengage_user_id = ev.moengage_user_id
WHERE ev.export_day >= '2026-06-26' AND ev.export_day <= '2026-12-19'
  AND ev.event IN ('FAQ Page Opened', 'Raise a Query', 'Dispute enrichment selection page Opened', 'Dispute enrichment proceed CTA clicked',
                   'Dispute list proceed tapped', 'Dispute Enrichment Selection Screen Loaded', 'Invoice FAQ Opened',
                   'TTO Product Selection Loaded', 'TTO Product Selected', 'TTO Offers and Discounts Page Opened', 'TTO Offers and Discounts Applied', 'TTO Proceed to Checkout',
                   'Renewal Offers Applied', 'Renewal Offers Removed',
                   'bundle_break_sheet_shown', 'bundle_break_confirmed', 'bundle_break_abandoned',
                   'ACM End Mandate status screen loaded', 'Autopay Renewals KM bottom sheet - Switch to manual payments',
                   'Refunds List View Page Opened', 'Refunds List View Page LOB Filter Interacted', 'Refund Details Page Opened',
                   'Refunds List View Page View Details CTA Tapped', 'Refund Tracking Details Opened',
                   'Renewal Tenure Selected', 'Products Selected for Renewal', 'Renewal Summary Page Opened',
                   'Autopay Pitch Accepted', 'ACM Renew Mandates cta clicked',
                   'CTD Merger Screen Opened', 'CTD Merger Prorated click Item Card', 'CTD Merger Details Toggle Clicked', 'CTD Merger Back Button Clicked',
                   'VAS Edit Page Opened', 'VAS Products Confirmed', 'VAS FOMO page Opened', 'VAS Covered Details Opened', 'Renewal VAS Products Confirmed')
GROUP BY 1, 2, 3, 4 HAVING day_n BETWEEN 0 AND 90
