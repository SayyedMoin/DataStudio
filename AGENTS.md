# DataStudio project rules

**NEEDS-DEVICE-CHECK** Use the supplied Microsoft VS Code DataStudio profile. Codex is the single primary assistant. The following rules apply to any assistant working in this project.

- **NEEDS-DEVICE-CHECK** Use uv-managed Python 3.12 and the locked environment. Keep dependency changes explicit, run uv lock after reviewed pin changes and verify Windows x64 wheel availability. Never depend on the machine's default interpreter.
- **NEEDS-DEVICE-CHECK** Use only synthetic data. Keep .env, data, results, credentials and notebook outputs out of Git. Review staged changes. Never push, publish, share, connect cloud accounts or mutate a remote resource without the user's approval.
- **NEEDS-DEVICE-CHECK** Keep the workbench extension-free apart from the approved Marketplace manifest in tools/extensions.json. Never generate a VSIX. Preserve all opt-in boundaries and record uncertain features in docs/UNVERIFIED.md.
- **NEEDS-DEVICE-CHECK** Keep tasks under DS: with process execution and UTF-8. Regenerate the profile and task files via .\.venv\Scripts\python.exe tools\profile.py after changing their sources. Machine settings belong outside the profile. Keep startupEditor in profile/user settings.
- **NEEDS-DEVICE-CHECK** Respect the 8 GB target. Default to 2GB and two DuckDB threads. Avoid always-on services and extra runtimes. Preserve short paths, explicit units, deterministic data, grain checks, newer-revision logic and exact replay comparisons.
- **NEEDS-DEVICE-CHECK** Run DS: Test Framework, DS: Test and DS: Lint after changes. Run the pipeline and dbt build for model changes. Check that the outputs reconcile. Never declare device, cloud or live editor success from mocked or Linux tests.
- **NEEDS-DEVICE-CHECK** Label every documentation claim VERIFIED for observed results or NEEDS-DEVICE-CHECK for untested behaviour. Keep commands, data and tool limitations reproducible.
