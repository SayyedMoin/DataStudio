# Memory on an 8 GB laptop

**VERIFIED** The default DuckDB connection requests 2GB and 2 threads. The pipeline, dbt runner, SQL, dashboard and local notebooks share the settings in studio/config.py. Environment variables override the local .env values. These are per-connection engine controls, not a total laptop or Python memory ceiling. The preview caps displayed rows, while the CSV can use more disk space.

**NEEDS-DEVICE-CHECK** Start with a small project. The optional energy lab uses 1,000 meters. Keep the 8 GB laptop on a single heavy workload. Look at memory, committed memory and disk utilisation in Task Manager before scaling. A RAM warning below 12 GiB is expected and advisory. Do not disable the Windows page file.

| Status | Phase | What to keep running |
| --- | --- | --- |
| NEEDS-DEVICE-CHECK | Build and test | Keep VS Code. Stop Streamlit and shut down unused notebook kernels. Close Desktop before rewriting Parquet. |
| NEEDS-DEVICE-CHECK | Investigate | Keep VS Code and one local kernel or one Streamlit process. Use small aggregates. Avoid opening raw tables as large text files. |
| NEEDS-DEVICE-CHECK | Design a report | Keep VS Code and Power BI Desktop. Import only the curated tables. Pause the app and local kernel before refresh. |
| NEEDS-DEVICE-CHECK | All three briefly | Close other tabs, shut down kernels, leave Desktop idle and use the small app. If paging starts, stop Streamlit with Ctrl+C. Do not refresh and rebuild concurrently. |

**NEEDS-DEVICE-CHECK** If memory stays tight, put DUCKDB_MEMORY_LIMIT=1GB and DUCKDB_THREADS=1 on separate lines in .env. Restart running processes and kernels. If a join then exceeds the budget, reduce the sample size before raising the limit. Keep free disk space for the environment, query output and temporary files. No local Spark, Docker, JDK or Conda installation is needed for the core path.
