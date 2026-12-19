# Items intentionally left unpinned

**NEEDS-DEVICE-CHECK** Each item below requires evidence from the installed product or an authoritative publisher. No unverified version, date, matcher or modelling server is configured.

| Item | Status | How to check |
| --- | --- | --- |
| powerbi-modeling-mcp | NEEDS-DEVICE-CHECK | Search Microsoft Learn and the official Microsoft publisher for the current product name, release notes, supported Desktop build, permissions and read/write behaviour. Examine a synthetic model with read-only access before considering a future opt-in. No entry is shipped. |
| GitHub Actions extension date | NEEDS-DEVICE-CHECK | Use Extensions → show the verified GitHub publisher → Version History. Record the release date for the installed version. No release date is assumed. |
| Dev Containers version | NEEDS-DEVICE-CHECK | Inspect the Microsoft listing and Version History. Compare with code --list-extensions --show-versions --profile DataStudio. Do not install merely to check it on an 8 GB device. |
| Streamlit readiness matcher | NEEDS-DEVICE-CHECK | Capture actual local start and stop output in the integrated terminal across several restarts. Confirm HTTP readiness in the integrated browser. Leave the matcher empty until verified. |
| CLI profile targeting | NEEDS-DEVICE-CHECK | Compare profile extension lists before and after installation and inspect the Profiles UI. Stop if the wrong profile changes. |
| Codex sandbox | NEEDS-DEVICE-CHECK | Read the Windows build printed by Doctor, review current support and run a harmless read-only request in the signed-in panel. Record the outcome without credentials. |
