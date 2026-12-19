select * from {{ ref('meter_days') }}
where missing_slots not between 0 and 48
   or (missing_slots > 0 and (status <> 'Recover readings' or abs_gap_gbp is not null))
   or (missing_slots = 0 and (
       status = 'Recover readings' or signed_gap_kwh is null
       or abs_gap_gbp is distinct from round(abs(signed_gap_kwh) * pence_per_kwh / 100, 2)
       or (status = 'Check billing') <> (abs(signed_gap_kwh) >= 5)
   ))
