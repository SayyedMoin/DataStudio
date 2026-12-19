# Start Here

**VERIFIED** This repo contains a Python 3.12 data workbench, a generated VS Code profile, a synthetic meter project and thirteen native process tasks. Version 1 ships no custom extension. [Test evidence](docs/VERIFICATION.md) distinguishes sandbox execution from target-machine checks.

**NEEDS-DEVICE-CHECK** Target Microsoft VS Code 1.147.0 x64 on Windows 11 26H2, Git 2.56.1 and 8 GB RAM. Keep the installed system Python 3.14.7 separate. Use only this folder's uv-managed Python 3.12. The stand-alone profile, optional connectors, cloud sessions and shortcuts need confirmation on the device.

## First launch

1. **NEEDS-DEVICE-CHECK** Use a new, empty destination. For Git history, run `git clone .\datastudio-v1.1.bundle C:\ds` from the download directory. For the ZIP, extract the inner datastudio folder to `C:\ds` so `C:\ds\bootstrap.ps1` exists, including the hidden dot folders. Run `git init -b main` once inside the extracted folder.
2. **NEEDS-DEVICE-CHECK** Open the folder in Microsoft VS Code, review the source and scripts before trusting them, and drag `DataStudio.code-profile` into VS Code or choose Profiles → Import Profile. Include extensions, create a separate profile and switch to it. Import once. Machine-scoped settings are stripped on export. `workbench.startupEditor` belongs in profile or user settings only.
3. **NEEDS-DEVICE-CHECK** In the integrated PowerShell terminal use the block below. If PowerShell already permits your reviewed scripts, skip the two policy and unblocking lines. The process policy ends when this terminal closes. Unblocking removes the downloaded-file mark from just the four named scripts. Respect Group Policy and use [manual setup](docs/GAPS.md) if scripts remain restricted. See [PowerShell execution policies](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_execution_policies).

~~~powershell
Set-Location C:\ds
Get-ExecutionPolicy -List
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
Get-Item -LiteralPath .\bootstrap.ps1, .\doctor.ps1, .\tools\common.ps1, .\ds-install-optional.ps1 | Unblock-File
.\bootstrap.ps1
.\doctor.ps1
~~~

**NEEDS-DEVICE-CHECK** For a single reviewed run on a device you manage, the alternative is `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\bootstrap.ps1`. This affects that process only. Use `.\.venv\Scripts\python.exe -B doctor.py` if later PowerShell scripts remain blocked. No permanent policy change is needed. Bootstrap announces winget before installing missing uv. If PATH is stale, open a new terminal.

**VERIFIED** Default bootstrap sets up Python only and preserves an existing `.env`. Two Linux PowerShell runs made zero VS Code CLI calls. The optional `-InstallExtensions` path compares IDs first. In a simulation it skipped a preinstalled ID and made zero further install calls on repeat.

**NEEDS-DEVICE-CHECK** If Profiles shows `DataStudio 1` or a different name, supply that exact name in place of the example below. The default is `DataStudio`. Check the profile in the editor before any repair, since `code --install-extension … --profile` targeting requires a live check. Run the third line only if the named profile exists and core IDs are missing.

~~~powershell
$env:DS_VSCODE_PROFILE = 'DataStudio 1'
.\doctor.ps1 -ProfileName $env:DS_VSCODE_PROFILE
.\bootstrap.ps1 -InstallExtensions -ProfileName $env:DS_VSCODE_PROFILE
~~~

**NEEDS-DEVICE-CHECK** For a renamed profile, the terminal variable applies to commands launched from that terminal. To pass it to DS: Doctor, set `DS_VSCODE_PROFILE` in your user environment and restart VS Code, or run Doctor manually with `-ProfileName`. An unavailable or empty profile gets a warning. A readable, incomplete inventory lists missing IDs.

**NEEDS-DEVICE-CHECK** Select Python: Select Interpreter → `C:\ds\.venv\Scripts\python.exe`. Choose the same path under Select Kernel for local notebooks. Check [SMOKE_TEST.md](SMOKE_TEST.md) and [activate the Git guard](docs/SECRETS.md) before committing.

**VERIFIED** The demo generates synthetic inputs locally. No datasets, credentials, Power BI binary or virtual environment are shipped. [Memory guidance](docs/MEMORY.md) covers the 8 GB setup.

## Task map

**NEEDS-DEVICE-CHECK** Try these links from a trusted Markdown view. [Run everything](command:workbench.action.tasks.runTask?%5B%22DS%3A%20Run%20Everything%22%5D) · [Data quality](command:workbench.action.tasks.runTask?%5B%22DS%3A%20Data%20Quality%22%5D) · [New analysis](command:workbench.action.tasks.runTask?%5B%22DS%3A%20New%20Analysis%22%5D) · [Doctor](command:workbench.action.tasks.runTask?%5B%22DS%3A%20Doctor%22%5D). Some Markdown previews block command links. Use the task picker below without weakening preview security.

**NEEDS-DEVICE-CHECK** Use Ctrl+Shift+P → Tasks: Run Task and filter by DS:. Keep Explorer, Source Control and Testing on the left, code in the centre, a results tab or Markdown preview alongside, Codex on the right and the terminal below.

| Area | Status | Entry point |
| --- | --- | --- |
| Explore | NEEDS-DEVICE-CHECK | Start with DS: Build energy data. Run sql/explore.sql with DS: Run SQL file. Try DS: Run SQL selection, then notebooks/explore.ipynb with Data Wrangler. |
| Engineer | NEEDS-DEVICE-CHECK | DS: Run Everything runs DS: Build energy data → DS: dbt build → DS: Data Quality → DS: Test in sequence. Use DS: Lint for Python checks. DS: Build scaled sample replaces the demo. Enter 1 to restore the default. |
| Cloud | NEEDS-DEVICE-CHECK | Open notebooks/colab.ipynb → Select Kernel → Colab. Use the [Databricks guide](docs/DATABRICKS.md) only when you need a separate remote lab. |
| Report | NEEDS-DEVICE-CHECK | DS: Start Streamlit → wait for the terminal URL → Browser: Open Integrated Browser → http://127.0.0.1:8501. Stop the task with Ctrl+C. See [PBIP and TMDL](docs/PBIP-TMDL.md). |
| Optional | NEEDS-DEVICE-CHECK | DS: Forecast compares a rolling baseline with Ridge. Run .\ds-install-optional.ps1 only if needed. Enter skips each tool. |
| Manage | NEEDS-DEVICE-CHECK | DS: Doctor, DS: New Analysis, Source Control, GitHub Pull Requests and Codex. New Analysis creates analyses/name with query.sql, explore.ipynb and brief.md. |

## Inspect a result

**NEEDS-DEVICE-CHECK** In Explorer right-click `results/last.csv` or `data/gold/FactDaily.parquet` → Open in Data Wrangler. Try sorting by `abs_gap_gbp` on the daily file. Check both menu entries on the laptop against [Microsoft’s file support list](https://code.visualstudio.com/docs/datascience/data-wrangler). For large CSVs, filter in SQL first.

**VERIFIED** The last cell of [explore.ipynb](notebooks/explore.ipynb) reads up to 500 CSV rows as text into `result_preview`. This preserves identifiers with leading zeroes. For typed results, use the notebook's DuckDB query cells against Parquet. The saved CSV contains the full successful result.

**NEEDS-DEVICE-CHECK** If Excel holds `results/last.csv` open, close the app using this file and repeat the query. If Power BI, a kernel or Streamlit holds a Parquet file, close the reader before rebuilding. See [recovery](docs/ARCHITECTURE.md). Use DS: Data Quality to audit existing exports without changing them.

## Shortcuts in the DataStudio profile

| Shortcut | Status | Action |
| --- | --- | --- |
| Ctrl+Alt+Enter | NEEDS-DEVICE-CHECK | SQL editor with a selection runs only the highlighted statement. With no selection it reads the saved file. Save first. |
| F5 | NEEDS-DEVICE-CHECK | Choose a pipeline, SQL file, quality, test or forecast configuration in Run and Debug. Set a breakpoint before starting. |
| Ctrl+Shift+B | NEEDS-DEVICE-CHECK | Default energy build |
| Ctrl+Alt+N | NEEDS-DEVICE-CHECK | New analysis |
| Ctrl+Alt+T | NEEDS-DEVICE-CHECK | pytest |
| Ctrl+Alt+D | NEEDS-DEVICE-CHECK | Doctor |
| Shift+Enter | NEEDS-DEVICE-CHECK | Run a notebook cell |
| Ctrl+Shift+G | NEEDS-DEVICE-CHECK | Source Control |
| Ctrl+Shift+P | NEEDS-DEVICE-CHECK | Command Palette and shortcut fallback |

**VERIFIED** The query runner streams all rows to results/last.csv and prints at most 500 rows. It handles one trusted SELECT or WITH statement. A failed query leaves the previous CSV intact. The local SQL views are daily, meters and readings. Profile snippet prefixes are dspq, dsgrain and dscheck. The workspace also supplies dsreview for SQL and dsduck for Python.

**NEEDS-DEVICE-CHECK** Selection and file execution have separate tasks because an empty selectedText variable can fail before Python starts. For large selections or shortcut conflicts use the saved-file task. SQL in Jupyter with Python DuckDB is the primary fallback. The preview cap is not a query cost limit.

## When you must leave VS Code

| Handoff | Status | Return to VS Code for |
| --- | --- | --- |
| Power BI Desktop visual design, applying external edits and refresh validation | NEEDS-DEVICE-CHECK | TMDL, SQL, model review and Git diffs |
| Fabric or Databricks administration, capacity and permissions | NEEDS-DEVICE-CHECK | Supported source and notebook work |
| Provider sign-in, consent or account recovery | NEEDS-DEVICE-CHECK | Kernel, connector and Codex sessions |
| Publishing, sharing, access review | NEEDS-DEVICE-CHECK | Local commits, source review and reproducible outputs |

**VERIFIED** [Architecture](docs/ARCHITECTURE.md) · [Memory](docs/MEMORY.md) · [Colab](docs/COLAB.md) · [Databricks](docs/DATABRICKS.md) · [Power BI](docs/PBIP-TMDL.md) · [Secrets](docs/SECRETS.md) · [Gaps](docs/GAPS.md) · [Unverified items](docs/UNVERIFIED.md) · [Project rules](AGENTS.md)
