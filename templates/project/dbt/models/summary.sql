{% set folder = env_var('DS_GOLD') | replace("'", "''") %}
select count(*) as total_rows from read_parquet('{{ folder }}/output.parquet')
