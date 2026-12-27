-- Missing device check: customers with no device_type (NULL).
-- Expected: 0 in clean data; planted: 1000 (5% of 20,000 customers).
SELECT customer_id
FROM customers
WHERE device_type IS NULL
ORDER BY customer_id;