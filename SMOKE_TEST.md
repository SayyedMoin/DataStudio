# Windows smoke test · 15 minutes after installation

| Time | Status | Check |
| --- | --- | --- |
| 0–3 min | NEEDS-DEVICE-CHECK | From the repository run ds.cmd doctor. Check the interpreter, pins and 12 extension IDs. A RAM warning on 8 GB is expected. |
| 3–6 min | NEEDS-DEVICE-CHECK | Run ds.cmd new check-one --template full and ds.cmd all. Expect four records, a dbt summary, test output and local results/scores.csv. |
| 6–8 min | NEEDS-DEVICE-CHECK | In VS Code reload the window, open projects/check-one/query.sql and press Ctrl+Alt+Enter. Inspect results/last.csv inside that project. |
| 8–10 min | NEEDS-DEVICE-CHECK | Open the project notebook. Select .venv and run the cells. Check the printed folder and four rows. Shut down the kernel. |
| 10–12 min | NEEDS-DEVICE-CHECK | DS: Start Streamlit. In the Integrated Browser open http://127.0.0.1:8501. Check the row count and stop with Ctrl+C. |
| 12–15 min | NEEDS-DEVICE-CHECK | Create check-two with the blank template. DS: Run All should report no workflow. DS: Open Project → check-one, then DS: Project Status. Check that both projects remain outside Git. |

**NEEDS-DEVICE-CHECK** Use unused names. Time-box the test and record errors. Keep old data in place. Cloud logins, PBIP and the energy example are optional.
