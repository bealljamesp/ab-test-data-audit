-- Timing check: events dated before their campaign's start date.
-- Expected: 0 in clean data. Planted: 507 events (see ground_truth.json).
SELECT
    e.event_id,
    e.customer_id,
    e.campaign_id,
    e.event_ts,
    c.start_date
FROM events AS e
JOIN campaigns AS c
    ON c.campaign_id = e.campaign_id
WHERE CAST(e.event_ts AS DATE) < c.start_date
ORDER BY e.event_id;