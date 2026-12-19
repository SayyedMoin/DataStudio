# Project architecture

**VERIFIED** The CLI and VS Code tasks dispatch the same project actions. The project file lives at projects/NAME/project.yml. Use `ds.cmd list`, `ds.cmd use NAME` and `ds.cmd status` to inspect the active selection. A single ignored .ds/active file is shared by windows in this checkout. Use `ds.cmd --project NAME sql` for a one-off override. Saved script, SQL and notebook paths must stay inside the selected project.

| Template | Status | Workflow |
| --- | --- | --- |
| analytics | VERIFIED | Quality, query and source test. Includes a dashboard. |
| engineering | VERIFIED | Python pipeline, dbt, reconciliation and test. |
| science | VERIFIED | Source check, numeric anomaly scores and test. |
| bi | VERIFIED | Build, reconcile, query and test. Includes a dashboard. |
| ai | VERIFIED | Check, offline tool dispatch and test. No model provider calls. |
| full | VERIFIED | Build, dbt, quality, query, anomaly scores and tests. Includes a dashboard. |
| blank | VERIFIED | Brief and empty configuration. Add your own steps. |

**NEEDS-DEVICE-CHECK** Edit project.yml to customize steps. For example, use this with the analytics template. Each quality query must return exactly one true value. Workflow order matters. Keep long-running dashboards outside the workflow. Omitted actions skip when invoked individually. A missing workflow step stops the run.

~~~yaml
name: retail
template: analytics
compute: local
sources:
  dataset: data/raw/sample.csv
steps:
  sql: query.sql
  test: tests
  notebook: explore.ipynb
  dashboard: dashboard.py
quality:
  - "select count(*) > 0 from dataset"
workflow: [quality, sql, test]
~~~

**VERIFIED** Import accepts a local CSV, JSON, JSONL, Parquet or first XLSX sheet. It writes a content-named Parquet snapshot and updates the YAML view mapping. The default alias dataset replaces the starter mapping. Use `--as customers` for another table. SQL sees project sources. Its terminal preview stops at 500 rows and results/last.csv holds the whole result. Export reads that CSV as text into results/last.parquet. Use the pipeline for type-preserving Parquet.

**NEEDS-DEVICE-CHECK** Review import types for dates and leading zeroes. Import rewrites YAML formatting and comments. Use small Excel files on 8 GB. Treat scripts, notebooks and SQL as trusted local code. Use only synthetic data. Quality and project tests are starting points. Add domain-specific rules before relying on results.

**NEEDS-DEVICE-CHECK** The default shared environment saves disk space. For separate project dependencies use `ds.cmd sync` once to seed pyproject.toml and uv.lock and build a local .venv. Manage changes with uv from the project folder, maintain Python 3.12 and select the nested kernel if needed. Script steps, dbt, notebooks, lint, tests and dashboards use that environment when present. The CLI, import, quality SQL and query runner use the shared engine. A project .env overrides root DuckDB defaults. Process environment wins.

**NEEDS-DEVICE-CHECK** The compute option records a notebook preference. Remote logins, storage and kernel choice are manual. CLI notebook runs stay local, execute the saved file and write a copy in results/. Use Select Kernel for interactive remote notebooks. Complex projects can add build, train, agent or quality Python paths and dbt project directories containing profiles.yml. Set either SQL quality rules or a quality script. Inline rules take precedence.

## Optional worked example

**VERIFIED** The energy lab is under examples/energy. Its own project.yml defines the workflow, model and data paths. All relative paths in the table below refer to this example folder. Running the example by explicit override leaves other projects selected.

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
