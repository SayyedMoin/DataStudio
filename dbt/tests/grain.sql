select meter_id,day_utc
from {{ ref('meter_days') }}
group by meter_id,day_utc having count(*) <> 1
