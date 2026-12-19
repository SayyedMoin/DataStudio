# Boundaries and recovery

**VERIFIED** Version 1 contains no custom extension, VSIX or webview. Its local commands use process tasks, a generated profile, notebooks, the terminal and a Streamlit app. Profile JSON and task links were parsed and tested independently of the VS Code host.

**NEEDS-DEVICE-CHECK** A first-party-style activity bar, native interactive results grid or dedicated walkthrough would require an extension or other provider. None is needed for the learning path. A future extension would only be worth considering for a persistent grid or single UI action that cannot be achieved reliably with tasks. The file and selection commands currently share one contextual keyboard shortcut.

## Device checks and fallbacks

| Status | Surface | Check or fallback |
| --- | --- | --- |
| NEEDS-DEVICE-CHECK | Profile | Import once into a fresh DataStudio profile. Inspect Profiles and code --list-extensions --profile DataStudio. The CLI combination --install-extension ... --profile needs a live check. Bootstrap is Python-only by default. For a renamed profile use -ProfileName with the actual display name. Use the Extensions panel if the CLI inventory is unreliable. |
| NEEDS-DEVICE-CHECK | Microsoft build | Pylance and Data Wrangler require Microsoft's supported VS Code distribution. Python may also install related tools and show duplicate interpreters. Match the full .venv path. Data Wrangler requires pandas and a local or connected Jupyter kernel and exports pandas code. |
| NEEDS-DEVICE-CHECK | Trust and linting | Review sources before trusting a folder. In restricted mode Ruff can ignore custom configuration. Notebook fixes can operate per cell. Use DS: Lint to check source files independently. |
| NEEDS-DEVICE-CHECK | File inspection | The listed Parquet viewer renders text and can truncate over 50 MB. Rainbow CSV offers colouring and RBQL, with large-file limits around 50 MB. Use Open in Data Wrangler on a small CSV or Parquet file, or inspect the bounded result_preview DataFrame in Jupyter. |
| NEEDS-DEVICE-CHECK | DuckDB | The optional community tools are secondary. The older choice has an extension-host heap constraint around 1.5 GB and an in-memory session can reset on close. The other is early-stage. No legacy SQLTools driver is required. |
| NEEDS-DEVICE-CHECK | Streamlit | No readiness regex was assumed. Start the background task only once. Wait for the terminal URL. Open Browser: Open Integrated Browser and enter http://127.0.0.1:8501 manually. Stop the existing task before restarting after code edits. No separate Streamlit extension is needed. |
| NEEDS-DEVICE-CHECK | dbt | Use the supplied Core-compatible extension. Do not install the competing dbt v2 extension that conflicts with the YAML integration. DS: dbt build passes a local profile even when editor discovery fails. |
| NEEDS-DEVICE-CHECK | Git | The PR extension's stated 1.141 gate is below the supplied 1.147.0 target. Use Source Control after initialising Git. The optional Actions UI needs a local checkout linked to the corresponding GitHub repo. This kit creates no remote and performs no push. |
| NEEDS-DEVICE-CHECK | Codex | The only scripted AI assistant is openai.chatgpt. Sign in with your eligible ChatGPT Plus account. Windows sandbox support is unverified. If the panel is unresponsive, check diagnostics and whether the Visual C++ Build Tools are required. WSL1 is unsupported. Do not change sandbox settings to bypass a failure. |
| NEEDS-DEVICE-CHECK | Optional tools | Quarto needs its separate CLI. The optional installer flags Dev Containers and Fabric Data Engineering as not recommended on 8 GB. They need an explicit INSTALL. |

## Recovery checks

**NEEDS-DEVICE-CHECK** Profile imports, optional CLI repair, F5 debug launches, code snippets, command links and task sequencing need a real editor check. Use the Command Palette task picker if links are inert. All commands also have explicit module arguments in .vscode/tasks.json.

**NEEDS-DEVICE-CHECK** Test an open Excel CSV and Power BI refresh separately with disposable synthetic files. Close the app using the file and retry. If the publisher reports an interrupted recovery, follow [the recovery guide](ARCHITECTURE.md) before reading data.

## Manual local setup

**NEEDS-DEVICE-CHECK** If PowerShell scripts are unavailable under local policy, use these individual commands from the repo in the VS Code terminal. The first command installs uv via winget if needed. Start a new terminal if PATH is stale. Import the profile separately, review extensions and run doctor. Avoid a different active virtual environment.

~~~powershell
winget install --id astral-sh.uv --exact --source winget
uv python install 3.12 --no-bin
uv sync --managed-python --python 3.12 --locked --no-build
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -B doctor.py
~~~

**NEEDS-DEVICE-CHECK** [VS Code profiles](https://code.visualstudio.com/docs/configure/profiles) · [CLI](https://code.visualstudio.com/docs/configure/command-line) · [Integrated browser](https://code.visualstudio.com/docs/debugtest/integrated-browser) · [uv installation](https://docs.astral.sh/uv/getting-started/installation/)
