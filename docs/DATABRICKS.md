# Optional remote engineering

**NEEDS-DEVICE-CHECK** Run .\ds-install-optional.ps1, choose only the Databricks entry and sign in through the official flow. The supplied v3 gate is VS Code 1.128 or later. The target 1.147.0 clears that version comparison. Remote execution depends on an appropriate Databricks Connect setup and a compatible target, with DBR 13.3 LTS or newer for applicable clusters. Verify the current serverless compatibility matrix before adding any dependency. Keep Connect out of this project's .venv.

**NEEDS-DEVICE-CHECK** Free Edition is serverless-only with variable fair-use quotas and no guaranteed uptime. Do not assume a compatible remote run target, unrestricted egress, persistent jobs or unlimited compute. If unavailable, stay local for the SQL and replay exercise. [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)

**NEEDS-DEVICE-CHECK** Databricks may use Free Edition data for training. Use synthetic data only. Do not sync the workspace root, secrets, workplace files or personal data. For a small lab, copy the stand-alone synthetic notebook only, test one run, compare its replay total and stop. Never create a paid compute target automatically. [Account comparison](https://docs.databricks.com/aws/en/getting-started/free-trial-vs-free-edition)

**NEEDS-DEVICE-CHECK** For Fabric use only the optional workspace integration and an authorised capacity. Avoid Windows device names, reserved characters, trailing dots and spaces in item names. The Local and Remote delete choice can remove local files. Back up sources and datasets outside Fabric before any change. Use the portal for capacity and permission management.
