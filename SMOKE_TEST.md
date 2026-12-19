# Windows smoke test | 18-minute time box

**NEEDS-DEVICE-CHECK** Target C:\ds on the supplied Windows laptop. Allow first-time downloads and sign-ins to finish separately. The timed checklist starts after initial bootstrap, with the profile imported and Git initialised. Skip remote activities when offline. Stop at the stated time and record any failure rather than waiting for a cloud service.

| Time | Status | Check | Expected evidence |
| --- | --- | --- | --- |
| 0–2 min | NEEDS-DEVICE-CHECK | Rerun .\bootstrap.ps1 from the VS Code PowerShell terminal. Inspect the profile. | Existing .env is retained, uv reports the environment current and the Python-only message appears. |
| 2–4 min | NEEDS-DEVICE-CHECK | Run .\doctor.ps1. Check interpreter, Windows build, Git, extensions and the registry result. | Python 3.12 in .venv. An 8 GB warning is expected. Disabled long paths are advisory. Use -ProfileName for a renamed profile. Require a nonzero Git scan count and resolve missing core IDs. Leave the registry alone. |
| 4–6 min | NEEDS-DEVICE-CHECK | Run DS: Run Everything. Read data/run.json and the dedicated task terminals. | 967 corrections, zero replay changes, 30,000 Gold rows. dbt, Data Quality and pytest finish in order. |
| 6–8 min | NEEDS-DEVICE-CHECK | Open sql/explore.sql. Press Ctrl+Alt+Enter with no selection. In a scratch .sql file save SELECT 42 AS n followed by a semicolon and SELECT 99 on the next line. Highlight only SELECT 42 AS n and repeat. | Three segments first, then the value 42 alone. If the shortcut is taken, compare DS: Run SQL file and DS: Run SQL selection. |
| 8–10 min | NEEDS-DEVICE-CHECK | Run sql/exceptions.sql. Create smoke-lab with DS: New Analysis twice. | Only 500 of 1,931 rows appear in the terminal. results/last.csv holds all rows and one header. Repeating creation preserves the three files. |
| 10–12 min | NEEDS-DEVICE-CHECK | Try Open in Data Wrangler on results/last.csv and data/gold/FactDaily.parquet. Run notebooks/explore.ipynb on .venv. Shut the kernel down. | Check the two file menus and result_preview. Missing readings carry no financial estimate. |
| 12–14 min | NEEDS-DEVICE-CHECK | Run DS: Forecast. Try dsreview in SQL and F5 with DS: Data Quality. | Training ends 23 January, evaluation begins 24 January. Quality checks leave run.json unchanged. |
| 14–16 min | NEEDS-DEVICE-CHECK | Run DS: Start Streamlit. Wait for the URL, then manually open http://127.0.0.1:8501 in Browser: Open Integrated Browser. Filter Shop. Stop with Ctrl+C. | £1,795.56 overall and £598.86 for Shop. No automatic readiness signal is assumed. |
| 16–18 min | NEEDS-DEVICE-CHECK | Open a .tmdl file, check syntax highlighting, run DS: Lint and inspect git status --short. | No credentials, generated datasets or environment files in Git. Record integration failures in your local brief. |

**NEEDS-DEVICE-CHECK** Separate checks after the timed run include Desktop model refresh, remote Colab sign-in, connector authentication, GitHub hosting and Codex sandbox support. No publishing is necessary.

**NEEDS-DEVICE-CHECK** Extra checks outside the time box include README command links, F5 breakpoints, reviewed Git hook activation and file locks. With a disposable SQL export open in Excel, repeat the query. If Excel denies replacement, expect a close-the-app message and the original CSV. With a locked Gold file, change the sample size and confirm a rejected refresh preserves the earlier totals. Release locks and restore the default build. See [recovery](docs/ARCHITECTURE.md).
