# Architecture

**VERIFIED** The default synthetic build covers 1,000 supply points for 30 January days in UTC. The root task regenerates deterministic files. Run the build before querying. The table below describes the executed default case.

| Status | Layer | Grain and purpose |
| --- | --- | --- |
| VERIFIED | data/bronze | Meter dimension, daily billing, base readings with duplicates and a separate correction batch. Readings are whole Wh. |
| VERIFIED | data/silver/readings.parquet | One row per meter, UTC date and zero-based half-hour slot. The highest revision wins. |
| VERIFIED | data/gold/FactDaily.parquet | One row per meter-day. Exclude days with missing slots from billing comparisons. |
| VERIFIED | data/gold/DimMeter.parquet | One row per meter, including a simulated segment and pence per kWh. |
| VERIFIED | data/run.json | Input counts, duplicate count, replay changes, status totals and illustrative review amount. |
| VERIFIED | results | The last successful SQL export, the local dbt warehouse and dbt test artefacts. |

## Replay and recovery

**VERIFIED** The generator writes fresh inputs under a temporary stage. The DuckDB MERGE inserts unseen keys and accepts a matched row only if the incoming revision is newer. Duplicate revisions with conflicting values raise an error. The build snapshots silver after applying corrections and compares both multisets with EXCEPT ALL in both directions after replay. It also compares the final rows to the known synthetic truth. The replay is incremental inside a full rebuild. It is not a persistent CDC service.

**VERIFIED** The publisher compares the staged files and leaves matching files untouched. It moves all changed old targets under `data/.publishing` before installing any new target. The summary goes last. Injected rename failures during backup, installation and summary write restored all prior bytes. A second simulated lock during recovery retained the blocked original and prevented new workbench connections from reading a mixed set.

**VERIFIED** DS: Data Quality independently reads the saved bronze, silver, gold and run log. It checks the latest revision for each slot, duplicates, row counts, missing intervals, dimension keys, billing differences, status labels and review amount. A test changed observed kWh while preserving the schema. The audit detected the change and left the damaged file untouched.

**NEEDS-DEVICE-CHECK** Keep one writer and stop all readers before building. Windows locks and sudden shutdowns require real-device checks. Multiple renames cannot give external readers a single atomic view. If the build reports a rollback, close the app using the named file, run DS: Data Quality on the previous dataset, then retry the build.

**NEEDS-DEVICE-CHECK** If `data/.publishing` remains, first confirm no build is active. Close Power BI, stop Streamlit and shut down kernels. Preserve the **whole** generated folder by moving it to a fresh location outside the repository, for example `Move-Item -LiteralPath .\data -Destination (Join-Path $env:TEMP ("ds-recovery-" + [guid]::NewGuid()))`. Stop if that move fails. Rebuild the synthetic sample at its previous scale and run DS: Data Quality before refreshing readers. Originals that could not be restored remain under the moved `.publishing` directory.

## Analysis and modelling

**VERIFIED** Incomplete days receive a null monetary gap. Fully observed differences of at least 5 kWh are flagged for review. The illustrative GBP value uses the absolute gap times the simulated unit tariff. It cannot establish an actual loss. A real GB model would need effective-dated contracts, missing invoice checks and the settlement calendar.

**VERIFIED** The dbt runner sets a local profile and paths explicitly. The meter_days model joins the Gold tables. segment_review rolls up the review queue. Nine tests cover keys, category values and reconciliation. The dbt runner uses the same memory and thread settings as the pipeline.

**VERIFIED** The forecast exercise uses yesterday and last week's actual kWh as features. It fits Ridge once on earlier complete days and evaluates rolling one-day predictions against a weekly baseline on the last seven eligible dates. This is not a seven-day-ahead forecast. Results describe synthetic inputs only.

**NEEDS-DEVICE-CHECK** For the next experiment, vary meter count with DS: Build scaled sample or run .\.venv\Scripts\python.exe -m studio.pipeline --meters 100 --days 30. Use DS: Build energy data to restore the default. Keep your own synthetic experiments under analyses/ and regenerate the shared demo separately.
