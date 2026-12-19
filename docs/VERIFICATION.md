# Verification record

**VERIFIED** Local checks ran on Linux with uv 0.13.15, a uv-managed 64-bit CPython 3.12.16 environment and Git 2.56.1. All reported results concern synthetic examples. A simulated CLI returned extension IDs during installer tests.

| Status | Check | Evidence |
| --- | --- | --- |
| VERIFIED | Python pins | All 14 direct packages installed at their exact versions. The final locked Linux sync and uv pip check passed. No final direct pin failed. |
| VERIFIED | Windows package availability | Exported the lock with hashes and used uv pip install with a separate target, Python 3.12, x86_64-pc-windows-msvc, --no-build and --require-hashes. The resolver staged 107 Windows-target packages. This checks availability and hashes only. |
| VERIFIED | Dependency choice | The initial dbt Core 1.12.8 dependency on an experimental parser produced a Linux wheel during the Windows-target check. Core 1.10.23 warned it was deprecated. Final pins are dbt-core 1.11.17 and dbt-duckdb 1.11.1. |
| VERIFIED | PowerShell | PowerShell 7.4.19 on Linux ran two default bootstraps with real uv in a folder with spaces. Snapshots matched and neither called code. With opt-in, a simulated absent profile stopped installation, a renamed profile received only the 11 missing IDs, a repeat installed none and an edited .env was retained. Optional skip and confirmation paths were exercised. |
| VERIFIED | Fault injection | Three simulated publication lock points restored the prior files. A second lock during rollback preserved the unresolved backup. A simulated CSV lock left the previous result intact. The independent audit caught a changed Gold amount. |
| VERIFIED | Workflow references | GitHub API responses for [checkout v7.0.1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) and [setup-uv v10.4.0](https://github.com/astral-sh/setup-uv/commit/1db35dd8eee11c5894872e0b383ae6c406cf738d) matched both full commit IDs and reported verified signatures. [uv 0.13.15](https://github.com/astral-sh/uv/releases/tag/0.13.15) listed Windows MSVC x64 and Linux GNU x64 releases. |
| VERIFIED | Default data | 1,443,655 base rows, 4,285 exact duplicates removed, 967 late corrections applied, 1,439,370 unique slots, zero replay updates and no row differences. Rebuilding left generated file hashes and timestamps unchanged in the test. |
| VERIFIED | Daily model | 30,000 rows with 28,069 OK, 630 recovery cases and 1,301 billing checks. Simulated review amount £1,795.56. Two dbt models and nine tests passed. |
| VERIFIED | Local ML | Train through 23 January 2026. The rolling holdout starts 24 January. On 6,559 synthetic test meter-days the weekly baseline MAE was 1.1056 kWh and Ridge MAE was 0.2119 kWh. |
| VERIFIED | App and notebooks | Streamlit AppTest exercised the full portfolio, Shop filter and recovery queue. All three notebook files executed in a local in-process IPython kernel. Socket-based Jupyter startup was blocked by this sandbox. No live server, cloud or VS Code result is inferred. |
| VERIFIED | Tests | All 26 pytest cases and Ruff passed. The portable doctor checked the managed runtime, lock, query, Git index, working files and tests. Its low-memory warning is advisory. |
| VERIFIED | Configuration | The generated profile, nested resource payloads, thirteen process task labels, five debug launches as JSON, two workspace snippets, UTF-8 flags, contextual SQL bindings, direct pins, tests, shortcuts and notebook schemas were checked locally. |
| NEEDS-DEVICE-CHECK | Desktop and services | Real winget, PowerShell on Windows, VS Code profile import, extension installation and activation, keyboard behaviour, memory, registry, Integrated Browser, socket-based notebooks, Data Wrangler, provider sign-in, Codex sandbox, Power BI and hosted GitHub Actions remain device or service checks. |

**VERIFIED** Reproduction sequence for the local core, from the repository root with uv available and the managed Python installed.

~~~text
uv sync --locked --managed-python --no-build
uv run --locked python -m pytest -q
uv run --locked python -m studio.pipeline
uv run --locked python -m studio.query sql/explore.sql
uv run --locked python -m studio.dbt_build
uv run --locked python -m studio.quality
uv run --locked python -m studio.forecast
uv run --locked python -B doctor.py --portable
~~~

**NEEDS-DEVICE-CHECK** Use the Windows smoke checklist after setup. The portable doctor omits Windows registry, OS, profile and editor checks. Its memory result describes whichever machine runs it.

## Private Windows CI

**NEEDS-DEVICE-CHECK** The workflow requests Ubuntu and Windows runners. The Windows job repeats bootstrap with uv already available and exercises CSV and Parquet replacement with open file handles in a temporary directory. Run the same probe on the laptop with `.\.venv\Scripts\python.exe -m tools.check_windows_locks`. It does not start VS Code, Excel, Power BI or a cloud kernel.

**NEEDS-DEVICE-CHECK** For an initial private push only, use a clean bundle clone with no unpublished personal commits. Skip creation if the private repository already exists. In the integrated terminal check `git remote -v` and `git log --oneline`, run Doctor and review the history. With the optional [GitHub CLI](https://cli.github.com/manual/gh_repo_create), authenticate to the intended personal account and check the exact destination. The remote name `github` keeps the local bundle origin separate. The commands below require a free repository name. Stop on any error.

~~~powershell
gh auth status
gh auth login --web --git-protocol https --scopes workflow
gh auth setup-git
$owner = gh api user --jq .login
if ($LASTEXITCODE -ne 0 -or !$owner) { throw 'Check GitHub authentication' }
gh repo create "$owner/datastudio" --private --source . --remote github
if ($LASTEXITCODE -ne 0) { throw 'Check the target before retrying' }
$visibility = gh repo view "$owner/datastudio" --json visibility --jq .visibility
if ($LASTEXITCODE -ne 0 -or $visibility -ne 'PRIVATE') { throw 'Private visibility required' }
git push -u github main
if ($LASTEXITCODE -ne 0) { throw 'Check repository and workflow permissions' }
gh run list --repo "$owner/datastudio" --branch main --limit 1
~~~

**NEEDS-DEVICE-CHECK** Skip login and credential setup when the right account and workflow permissions are already configured. Review both jobs in Actions and confirm the run targets `git rev-parse HEAD`. A successful hosted run would still leave interactive UI, winget installation and laptop memory checks outstanding.
