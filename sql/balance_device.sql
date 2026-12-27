-- Balance check, device type: assigned customers by device and group.
-- Excludes the 126 customers assigned to both groups.
-- Missing device types (NULL) form their own group.
-- Expected: group shares similar across devices; no planted defect.
SELECT c.device_type, a."group", COUNT(*) AS n
FROM customers AS c
JOIN assignments AS a
    ON a.customer_id = c.customer_id
WHERE c.customer_id NOT IN (
    SELECT customer_id
    FROM assignments
    GROUP BY customer_id
    HAVING COUNT(DISTINCT "group") > 1
)
GROUP BY c.device_type, a."group"
ORDER BY c.device_type, a."group";