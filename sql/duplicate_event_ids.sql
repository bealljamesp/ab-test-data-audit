-- Duplicate check, IDs: event_id values that appear more than once.
-- Expected: 0 in clean data; planted: see ground_truth.json (duplicate_event).
SELECT event_id, COUNT(*) AS n
FROM events
GROUP BY event_id
HAVING COUNT(*) > 1
ORDER BY event_id;