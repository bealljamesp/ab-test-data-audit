-- Timing check, joined through assignments: events dated before the start
-- of the campaign the customer was assigned to.
-- Expected: 0 in clean data. Planted: 507 events (see ground_truth.json).
SELECT DISTINCT
    e.event_id,
    e.customer_id,
    e.campaign_id AS event_campaign_id,
    a.campaign_id AS assigned_campaign_id,
    e.event_ts,
    c.start_date
FROM events AS e
JOIN assignments AS a
    ON a.customer_id = e.customer_id
JOIN campaigns AS c
    ON c.campaign_id = a.campaign_id
WHERE CAST(e.event_ts AS DATE) < c.start_date
ORDER BY e.event_id;