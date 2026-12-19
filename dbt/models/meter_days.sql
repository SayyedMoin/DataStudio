{% set gold = env_var('DS_GOLD', '../data/gold') | replace("'", "''") %}
select d.*, m.segment, m.pence_per_kwh
from read_parquet('{{ gold }}/FactDaily.parquet') d
left join read_parquet('{{ gold }}/DimMeter.parquet') m using (meter_id)
