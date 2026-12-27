-- Both-groups check: customers with more than one distinct group label.
-- Expected: 0 in clean data; planted: 126 customers (see ground_truth.json).
SELECT customer_id
FROM assignments
GROUP BY customer_id
HAVING COUNT(DISTINCT "group") > 1
ORDER BY customer_id;