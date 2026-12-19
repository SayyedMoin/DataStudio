# Verification

**VERIFIED** Version 2 passed 40 pytest cases on Linux with uv-managed Python 3.12. Tests cover seven template layouts, an unrelated retail source in five formats, active project isolation, workflow failure, sensitive paths, a Streamlit AppTest and energy replay. The full project and the separate energy workflow ran locally.

**NEEDS-DEVICE-CHECK** Inspect the latest GitHub Actions run for hosted Windows CMD, local kernel and Ubuntu checks. This sandbox restricts kernel sockets. Confirm real editor activation, interactive kernels, external readers and memory behaviour using the smoke test.

**NEEDS-DEVICE-CHECK** Reproduce the principal checks from a trusted checkout in Windows CMD.

~~~cmd
ds.cmd setup
ds.cmd new trial --template full
ds.cmd all
ds.cmd notebook
ds.cmd --project @energy all
ds.cmd doctor
~~~
