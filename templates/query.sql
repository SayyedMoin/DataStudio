-- Run DS: Build energy data once, then change this query to answer your question.
SELECT status, count(*) AS meter_days
FROM daily
GROUP BY status ORDER BY meter_days DESC;
