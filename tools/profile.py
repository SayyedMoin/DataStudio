"""Render deterministic VS Code JSON, keeping platform/profile settings separate."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pretty(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def profile(manifest):
    keys = []
    for label, condition in [
        ("Run SQL selection", "editorHasSelection"),
        ("Run SQL file", "!editorHasSelection"),
    ]:
        keys.append(
            {
                "key": "ctrl+alt+enter",
                "command": "workbench.action.tasks.runTask",
                "args": "DS: " + label,
                "when": "editorTextFocus && resourceExtname == .sql && " + condition,
            }
        )
    for key, task in [
        ("ctrl+alt+n", "New Analysis"),
        ("ctrl+alt+t", "Test"),
        ("ctrl+alt+d", "Doctor"),
    ]:
        keys.append(
            {
                "key": key,
                "command": "workbench.action.tasks.runTask",
                "args": "DS: " + task,
                "when": "workspaceFolderCount > 0 && !terminalFocus",
            }
        )
    settings = {
        "workbench.startupEditor": "readme",
        "workbench.editor.enablePreview": False,
        "workbench.colorCustomizations": {
            "statusBar.background": "#18554F",
            "statusBar.foreground": "#FFFFFF",
            "tab.activeBorderTop": "#50C2A2",
        },
    }
    snippets = {
        "Parquet preview": {
            "scope": "sql",
            "prefix": "dspq",
            "body": [
                "SELECT * FROM read_parquet('data/gold/${1:FactDaily}.parquet') LIMIT ${2:50};"
            ],
        },
        "Duplicate key": {
            "scope": "sql",
            "prefix": "dsgrain",
            "body": [
                "SELECT ${1:meter_id, day_utc}, count(*) AS n FROM ${2:daily}",
                "GROUP BY ALL HAVING n > 1;",
            ],
        },
        "DataFrame checks": {
            "scope": "python",
            "prefix": "dscheck",
            "body": ["print(${1:df}.shape)", "print(${1:df}.isna().sum())", "${1:df}.head()"],
        },
    }
    # Profile resource payloads are JSON strings. Windows uses Platform.Windows == 3.
    return {
        "name": manifest["profile"],
        "settings": json.dumps({"settings": pretty(settings)}),
        "keybindings": json.dumps({"platform": 3, "keybindings": pretty(keys)}),
        "snippets": json.dumps({"snippets": {"datastudio.code-snippets": pretty(snippets)}}),
        "extensions": json.dumps([{"identifier": {"id": name}} for name in manifest["core"]]),
    }


def tasks():
    root = "${workspaceFolder}"
    entries = []

    def add(label, args, *, group=None, background=False, env=None, detail=None):
        task = {
            "label": "DS: " + label,
            "type": "process",
            "command": root + "/.venv/bin/python",
            "windows": {"command": root + r"\.venv\Scripts\python.exe"},
            "args": args,
            "options": {
                "cwd": root,
                "env": {
                    "PYTHONUTF8": "1",
                    "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
                    "OMP_NUM_THREADS": "1",
                    "OPENBLAS_NUM_THREADS": "1",
                    **(env or {}),
                },
            },
            "presentation": {"reveal": "always", "panel": "dedicated", "clear": True},
            "problemMatcher": [],
        }
        if group:
            task["group"] = {"kind": group, "isDefault": True}
        if background:
            task["isBackground"] = True
        if detail:
            task["detail"] = detail
        entries.append(task)

    add("New Analysis", ["-m", "studio.analysis", "${input:analysisName}"])
    add("Build energy data", ["-m", "studio.pipeline"], group="build")
    add(
        "Build scaled sample",
        ["-m", "studio.pipeline", "--scale", "${input:scale}"],
        detail="Replaces the generated sample. Scale 1 restores the default.",
    )
    add(
        "Run SQL file",
        ["-m", "studio.query", "${file}"],
        detail="Run one statement from the active saved .sql file.",
    )
    add(
        "Run SQL selection",
        ["-m", "studio.query", "${file}", "--selection"],
        env={"DS_SQL_SELECTION": "${selectedText}"},
        detail="Only with a highlighted SQL statement.",
    )
    add("Test", ["-m", "pytest", "-q"], group="test")
    add("Lint", ["-m", "ruff", "check", "studio", "tests", "tools", "doctor.py", "dashboard.py"])
    add("dbt build", ["-m", "studio.dbt_build"])
    add(
        "Data Quality",
        ["-m", "studio.quality"],
        detail="Reconcile published Parquet files without rebuilding.",
    )
    add(
        "Run Everything",
        ["-m", "pytest", "-q"],
        detail="Rebuild the default sample, run dbt, audit the data, then run pytest.",
    )
    entries[-1].update(
        dependsOrder="sequence",
        dependsOn=["DS: Build energy data", "DS: dbt build", "DS: Data Quality"],
    )
    add("Forecast", ["-m", "studio.forecast"])
    add(
        "Start Streamlit",
        [
            "-m",
            "streamlit",
            "run",
            "dashboard.py",
            "--server.address=127.0.0.1",
            "--server.port=8501",
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
            "--server.fileWatcherType=none",
        ],
        background=True,
        detail="NEEDS-DEVICE-CHECK | No readiness matcher. Wait for the URL and use Browser: Open Integrated Browser.",
    )
    add("Doctor", ["-B", "doctor.py"])
    return {
        "version": "2.0.0",
        "tasks": entries,
        "inputs": [
            {
                "id": "analysisName",
                "type": "promptString",
                "description": "Analysis name (lowercase, e.g. retail-demand)",
            },
            {
                "id": "scale",
                "type": "promptString",
                "description": "Positive multiple of 1,000 meters. Start small on 8 GB.",
                "default": "1",
            },
        ],
    }


def launch():
    root = "${workspaceFolder}"
    configurations = []
    for label, module, args in [
        ("Build energy data", "studio.pipeline", []),
        ("Run SQL file", "studio.query", ["${file}"]),
        ("Data Quality", "studio.quality", []),
        ("Test", "pytest", ["-x", "-q"]),
        ("Forecast", "studio.forecast", []),
    ]:
        configurations.append(
            {
                "name": "DS: " + label,
                "type": "debugpy",
                "request": "launch",
                "module": module,
                "args": args,
                "cwd": root,
                "python": root + "/.venv/bin/python",
                "windows": {"python": root + r"\.venv\Scripts\python.exe"},
                "console": "integratedTerminal",
                "justMyCode": True,
                "env": {
                    "PYTHONUTF8": "1",
                    "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
                    "OMP_NUM_THREADS": "1",
                    "OPENBLAS_NUM_THREADS": "1",
                },
            }
        )
    return {"version": "0.2.0", "configurations": configurations}


def workspace_snippets():
    return {
        "Daily exceptions": {
            "scope": "sql",
            "prefix": "dsreview",
            "description": "Review meter-days by absolute gap",
            "body": [
                "SELECT meter_id, day_utc, status, abs_gap_gbp",
                "FROM daily WHERE status = '${1:Check billing}'",
                "ORDER BY abs_gap_gbp DESC, meter_id, day_utc LIMIT ${2:50};",
            ],
        },
        "Local DuckDB preview": {
            "scope": "python",
            "prefix": "dsduck",
            "description": "Use the local DuckDB settings and a bounded DataFrame",
            "body": [
                "from studio.config import connect",
                "",
                "with connect() as db:",
                '    df = db.sql("SELECT * FROM ${1:daily} LIMIT ${2:100}").df()',
                "df.head()",
            ],
        },
    }


def rendered():
    manifest = json.loads((ROOT / "tools/extensions.json").read_text(encoding="utf-8"))
    return {
        "DataStudio.code-profile": profile(manifest),
        ".vscode/tasks.json": tasks(),
        ".vscode/launch.json": launch(),
        ".vscode/datastudio.code-snippets": workspace_snippets(),
        ".vscode/extensions.json": {"recommendations": manifest["core"]},
    }


if __name__ == "__main__":
    for path, obj in rendered().items():
        file = ROOT / path
        content = pretty(obj).encode()
        if not file.exists() or file.read_bytes() != content:
            file.write_bytes(content)
