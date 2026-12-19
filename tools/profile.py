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
            "body": ["SELECT * FROM read_parquet('data/gold/${1:output}.parquet') LIMIT ${2:50};"],
        },
        "Duplicate key": {
            "scope": "sql",
            "prefix": "dsgrain",
            "body": [
                "SELECT ${1:id}, count(*) AS n FROM ${2:dataset}",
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

    import sys

    sys.path.insert(0, str(ROOT))
    from studio.workbench import TEMPLATES

    def task(label, *args, **kwargs):
        add(label, ["-m", "studio", *args], **kwargs)

    task(
        "New Project",
        "new",
        "${input:project}",
        "--template",
        "${input:kind}",
        "--compute",
        "${input:compute}",
    )
    task(
        "Open Project",
        "use",
        "${input:existing}",
        detail="Select the active folder by name. Use List Projects for names.",
    )
    task("List Projects", "list")
    task("Project Status", "status")
    task("New Analysis", "analysis", "${input:analysisName}")
    task("Import Data", "import", "${input:source}", "--as", "${input:alias}")
    task("Profile Data", "profile")
    task("Run SQL file", "sql", "${file}")
    task(
        "Run SQL selection",
        "sql",
        "${file}",
        "--selection",
        env={"DS_SQL_SELECTION": "${selectedText}"},
    )
    task("Run Python", "python", "${file}")
    task("Run Notebook", "notebook", "${file}")
    task("Build Pipeline", "build", group="build")
    task("Run All", "all", detail="Run the selected project's workflow in project.yml order.")
    for label, cmd in [
        ("Data Quality", "quality"),
        ("dbt build", "dbt"),
        ("Train Model", "train"),
        ("Run Agent", "agent"),
        ("Export Results", "export"),
        ("Sync Environment", "sync"),
        ("Lint", "lint"),
    ]:
        task(label, cmd)
    task("Test", "test", group="test")
    task(
        "Start Streamlit",
        "dashboard",
        "--server.address=127.0.0.1",
        background=True,
        detail="NEEDS-DEVICE-CHECK | Open http://127.0.0.1:8501 manually after startup.",
    )
    add("Doctor", ["-B", "doctor.py"])
    add("Test Framework", ["-m", "pytest", "-q"])

    def prompt(name, desc):
        return dict(id=name, type="promptString", description=desc)

    return {
        "version": "2.0.0",
        "tasks": entries,
        "inputs": [
            prompt("project", "New project name (lowercase)"),
            prompt("existing", "Existing project name, or @name for a bundled example"),
            prompt("analysisName", "Analysis name (lowercase)"),
            prompt("source", "Absolute path of a synthetic local source"),
            {**prompt("alias", "SQL view to register"), "default": "dataset"},
            dict(
                id="kind",
                type="pickString",
                description="Project template",
                options=list(TEMPLATES),
                default="analytics",
            ),
            dict(
                id="compute",
                type="pickString",
                description="Notebook preference only. CLI execution stays local.",
                options=["local", "colab", "databricks", "fabric"],
                default="local",
            ),
        ],
    }


def launch():
    root = "${workspaceFolder}"
    configs = []
    for t in tasks()["tasks"]:
        if t["label"] not in (
            "DS: Run All",
            "DS: Run SQL file",
            "DS: Run Python",
            "DS: Data Quality",
            "DS: Build Pipeline",
            "DS: Test",
        ):
            continue
        configs.append(
            dict(
                name=t["label"],
                type="debugpy",
                request="launch",
                module="studio",
                args=t["args"][2:],
                python=t["command"],
                windows={"python": t["windows"]["command"]},
                cwd=root,
                env=t["options"]["env"],
                console="integratedTerminal",
                subProcess=True,
            )
        )
    return {"version": "0.2.0", "configurations": configs}


def workspace_snippets():
    return {
        "Preview table": {
            "scope": "sql",
            "prefix": "dspreview",
            "body": ["SELECT * FROM ${1:dataset} LIMIT ${2:100};"],
        },
        "Project DuckDB": {
            "scope": "python",
            "prefix": "dsduck",
            "body": [
                "from studio.config import connect",
                "from studio.workbench import current",
                "with connect(current()) as db:",
                '    df = db.sql("select * from ${1:dataset} limit 100").df()',
                "print(df.head())",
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
