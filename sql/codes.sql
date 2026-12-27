-- Codes check: events with campaign_id = 0, meaning no campaign.
-- Expected: 0 in clean data. Planted: 761 events (see ground_truth.json).
SELECT DISTINCT
    event_id,
    customer_id,
    campaign_id,
    event_ts,
    event_type
FROM events
WHERE campaign_id = 0
ORDER BY event_id;