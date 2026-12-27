-- Balance check, region: assigned customers by region and group.
-- Excludes the 126 customers assigned to both groups.
-- Expected: group shares similar across regions; no planted defect.
SELECT c.region, a."group", COUNT(*) AS n
FROM customers AS c
JOIN assignments AS a
    ON a.customer_id = c.customer_id
WHERE c.customer_id NOT IN (
    SELECT customer_id
    FROM assignments
    GROUP BY customer_id
    HAVING COUNT(DISTINCT "group") > 1
)
GROUP BY c.region, a."group"
ORDER BY c.region, a."group";