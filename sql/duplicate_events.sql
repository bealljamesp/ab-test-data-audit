-- Duplicate check: extra event rows beyond the first for each event_id.
-- Expected: 0 in clean data; planted: 254 (25,615 rows, 25,361 distinct).
SELECT COUNT(*) - COUNT(DISTINCT event_id) AS duplicate_rows
FROM events;