# Start Here · DataStudio 2

**VERIFIED** Each project has its own sources, scripts, SQL, workflow, tests and results. No project is selected on a new checkout. The workbench never falls back to the energy demo. Local work stays under ignored projects/ and .ds/ folders.

## Update from a GitHub clone

**NEEDS-DEVICE-CHECK** Close old dashboards, notebooks and Power BI readers. Check your branch, remote and edits first. Use the following in Windows CMD if origin points to SayyedMoin/DataStudio and you are on main. Keep edited files. If Git stops, inspect the message before continuing. For a new checkout use `git clone https://github.com/SayyedMoin/DataStudio.git C:\ds` instead of pulling. A bundle clone has a separate history and needs a fresh directory.

~~~cmd
cd /d C:\ds
git status -sb
git remote -v
git pull --ff-only origin main && ds.cmd setup
~~~

**NEEDS-DEVICE-CHECK** Start a new terminal if uv was just installed. If script policy blocks setup, review bootstrap.ps1 and see [manual setup](docs/GAPS.md). Setup keeps the managed 3.12 environment and adds Excel support. Old root data, results and analyses are retained locally and remain separate. Copy reviewed synthetic inputs using the import command.

## Start a project

**NEEDS-DEVICE-CHECK** From C:\ds run the following commands. The full template uses a tiny synthetic table so you can try every stage without your own data. Use analytics for SQL-only work.

~~~cmd
ds.cmd new sandbox --template full
ds.cmd all
ds.cmd status
code --profile DataStudio C:\ds
~~~

**NEEDS-DEVICE-CHECK** In VS Code run Developer: Reload Window if already open. Keep your existing profile, interpreter and extensions. Tasks, launch configurations and workspace snippets update with Git. The previously imported profile keeps its old sample-specific dspq and dsgrain snippets. Use dspreview and dsduck from the workspace instead. For a completely fresh profile import DataStudio.code-profile once via Profiles under a new name and use that exact name for the CLI and DS_VSCODE_PROFILE. Settings scoped to the machine stay local. workbench.startupEditor belongs in profile or user settings.

**NEEDS-DEVICE-CHECK** Use Ctrl+Shift+P → Tasks: Run Task → DS:. Some previews block [New Project](command:workbench.action.tasks.runTask?%5B%22DS%3A%20New%20Project%22%5D) and [Run All](command:workbench.action.tasks.runTask?%5B%22DS%3A%20Run%20All%22%5D). Use the picker when needed. DS: Open Project changes the shared active selection in this checkout. Opening a file alone leaves that selection unchanged.

## Task map

| Area | Status | Common actions |
| --- | --- | --- |
| Explore | NEEDS-DEVICE-CHECK | Import Data, Profile Data, Run SQL file or selection, Run Python, Run Notebook, Export Results. Open results/last.csv in Data Wrangler. |
| Engineer | NEEDS-DEVICE-CHECK | Build Pipeline, dbt build, Data Quality, Test, Lint and Run All follow the selected project. |
| Cloud | NEEDS-DEVICE-CHECK | Select the remote notebook kernel manually. See [Colab](docs/COLAB.md) and [Databricks](docs/DATABRICKS.md). |
| Report | NEEDS-DEVICE-CHECK | Start Streamlit. Wait for the URL and open http://127.0.0.1:8501 via Browser: Open Integrated Browser. Stop with Ctrl+C before rebuilding. |
| Optional | NEEDS-DEVICE-CHECK | Train Model, Run Agent, Sync Environment. See [memory](docs/MEMORY.md) and [gaps](docs/GAPS.md). |
| Manage | NEEDS-DEVICE-CHECK | New Project, Open Project, List Projects, Project Status, New Analysis, Doctor and Test Framework. Use Source Control and Codex. |

**NEEDS-DEVICE-CHECK** Ctrl+Alt+Enter runs the SQL selection or saved file. Ctrl+Shift+B builds. Ctrl+Alt+N creates an analysis inside the project. Ctrl+Alt+T runs project tests. Ctrl+Alt+D starts Doctor. F5 opens debug configurations. Use the .venv kernel for local notebooks.

## Your own synthetic source

**NEEDS-DEVICE-CHECK** Create a project, replace the default dataset with a local synthetic source and query it. Update the example path before running import. Use absolute paths for imports, project-relative paths for scripts and SQL. See [project configuration](docs/ARCHITECTURE.md).

~~~cmd
ds.cmd new retail --template analytics
ds.cmd import "C:\samples\sales.csv"
ds.cmd profile
ds.cmd all
ds.cmd sql query.sql
ds.cmd export
ds.cmd dashboard
~~~

## When you must leave VS Code

| Status | Handoff |
| --- | --- |
| NEEDS-DEVICE-CHECK | Power BI Desktop for visual design and refresh. See [TMDL](docs/PBIP-TMDL.md). |
| NEEDS-DEVICE-CHECK | Fabric or Databricks administration, sign-in, permissions and publishing. |

**NEEDS-DEVICE-CHECK** Read [Git safeguards](docs/SECRETS.md), [smoke checks](SMOKE_TEST.md), [verification](docs/VERIFICATION.md) and [device checks](docs/UNVERIFIED.md). For the optional sample only, run `ds.cmd --project @energy all`. It leaves your active selection alone.
