-- SRM check: count of assignment rows per group.
-- Expected: control and treatment roughly 50/50 in clean data;
-- planted: 52/48 after inject_srm (see ground_truth.json).
SELECT "group", COUNT(*) AS n
FROM assignments
GROUP BY "group"
ORDER BY "group";