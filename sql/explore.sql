-- Run this file, or select a single statement in your own saved .sql file.
-- A day without 48 readings gets no billing exposure.
SELECT segment,
       count(*) AS meter_days,
       count(*) FILTER (WHERE missing_slots > 0) AS incomplete_days,
       round(coalesce(sum(abs_gap_gbp) FILTER (WHERE status='Check billing'), 0), 2) AS review_gbp,
       round(1000 * coalesce(sum(abs_gap_gbp) FILTER (WHERE status='Check billing'),0)
         / nullif(count(*) FILTER (WHERE missing_slots=0),0),2) AS gbp_per_1000_complete_days
FROM daily JOIN meters USING (meter_id)
GROUP BY segment ORDER BY gbp_per_1000_complete_days DESC, segment;
