-- Balance check, traffic source: assigned customers by source and group.
-- Source is lowercased first, so DISPLAY and display count as one source.
-- Excludes the 126 customers assigned to both groups.
-- Expected: group shares similar across sources; no planted balance defect.
SELECT LOWER(c.traffic_source) AS source, a."group", COUNT(*) AS n
FROM customers AS c
JOIN assignments AS a
    ON a.customer_id = c.customer_id
WHERE c.customer_id NOT IN (
    SELECT customer_id
    FROM assignments
    GROUP BY customer_id
    HAVING COUNT(DISTINCT "group") > 1
)
GROUP BY LOWER(c.traffic_source), a."group"
ORDER BY source, a."group";