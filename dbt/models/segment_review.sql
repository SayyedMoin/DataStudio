select segment, count(*) as meter_days,
       sum(missing_slots) as missing_intervals,
       count(*) filter (where status='Check billing') as reviews,
       round(coalesce(sum(abs_gap_gbp) filter (where status='Check billing'),0),2) as review_gbp
from {{ ref('meter_days') }}
group by segment
