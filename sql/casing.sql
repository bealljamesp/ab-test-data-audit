-- Casing check: traffic_source values that are not all lowercase.
-- Expected: 0 in clean data; planted: 2000 (10% of 20,000 customers).
SELECT customer_id, traffic_source
FROM customers
WHERE traffic_source <> LOWER(traffic_source)
ORDER BY customer_id;