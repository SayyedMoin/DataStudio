"""Project selection, scaffolding and reproducible local execution."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath

import yaml

from studio.config import ROOT, connect
from studio.query import run

TEMPLATES = {
    "analytics": ["quality", "sql", "test"],
    "engineering": ["build", "dbt", "quality", "test"],
    "science": ["quality", "train", "test"],
    "bi": ["build", "quality", "sql", "test"],
    "ai": ["quality", "agent", "test"],
    "full": ["build", "dbt", "quality", "sql", "train", "test"],
    "blank": [],
}
FILES = {
    "build": "pipeline.py",
    "dbt": "dbt",
    "test": "tests",
    "train": "train.py",
    "agent": "agent.py",
    "dashboard": "dashboard.py",
    "notebook": "explore.ipynb",
    "sql": "query.sql",
}
ACTIVE = ROOT / ".ds/active"


def inside(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Outside {root}: {name}")
    return path


def location(name):
    key = name.removeprefix("@")
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", key) or PureWindowsPath(key).is_reserved():
        raise ValueError("Use a short lowercase name, e.g. retail-demo.")
    folder = "examples" if name.startswith("@") else "projects"
    path = ROOT / folder / key
    if path.resolve() != path:
        raise ValueError("Linked project directories are unsupported")
    return path


def read(root):
    cfg = yaml.safe_load(inside(root, "project.yml").read_text(encoding="utf-8"))
    if (
        not isinstance(cfg, dict)
        or not isinstance(cfg.get("steps"), dict)
        or not isinstance(cfg.get("workflow"), list)
    ):
        raise ValueError("Expected steps mapping and workflow list in project.yml")
    return cfg


def current(name=None):
    if not name and not ACTIVE.exists():
        raise ValueError("No project selected. Run ds.cmd new first-project or DS: New Project.")
    root = location(name or ACTIVE.read_text().strip())
    read(root)
    return root


def use(name):
    root = current(name)
    inside(ROOT, ".ds").mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=ACTIVE.parent, delete=False, mode="w") as tmp:
        tmp.write(name)
    Path(tmp.name).replace(ACTIVE)
    print("Active project:", root)


def new(name, kind, compute):
    if name.startswith("@"):
        raise ValueError("Examples cannot be created here")
    dest = location(name)
    if dest.exists():
        cfg = read(dest)
        if cfg.get("template") != kind or cfg.get("compute") != compute:
            raise ValueError(
                "Project exists. Use 'use' to select it without changing its template."
            )
        return use(name)
    dest.parent.mkdir(exist_ok=True)
    template = ROOT / "templates"
    workflow = TEMPLATES[kind]
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        root = Path(temp) / name
        root.mkdir()
        for sub in ("data/raw", "results", "analyses"):
            (root / sub).mkdir(parents=True)
        shutil.copyfile(template / "brief.md", root / "brief.md")
        cfg = dict(
            name=name, template=kind, compute=compute, workflow=workflow, steps={}, sources={}
        )
        if kind != "blank":
            for step, filename in FILES.items():
                if (
                    step not in workflow
                    and step not in ("sql", "notebook")
                    and not (step == "dashboard" and kind in ("bi", "full", "analytics"))
                ):
                    continue
                source = (
                    template / filename
                    if step in ("sql", "notebook")
                    else template / "project" / filename
                )
                if source.is_dir():
                    shutil.copytree(
                        source, root / filename, ignore=shutil.ignore_patterns("__pycache__")
                    )
                else:
                    shutil.copyfile(source, root / filename)
                cfg["steps"][step] = filename
            (root / "data/raw/sample.csv").write_text("id,amount\n1,15\n2,18\n3,42\n4,20\n")
            cfg["sources"]["dataset"] = "data/raw/sample.csv"
            cfg["quality"] = ["select count(*) > 0 from dataset"]
            if "build" in workflow:
                cfg["sources"]["output"] = "data/gold/output.parquet"
                cfg["quality"].append(
                    "select (select count(*) from output)=(select count(*) from dataset)"
                )
        (root / "project.yml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        root.rename(dest)
    use(name)


def ingest(root, source, alias):
    if root.parent == ROOT / "examples":
        raise ValueError("Import into a local project, not an example.")
    if not re.fullmatch("[a-z][a-z0-9_]*", alias):
        raise ValueError("Use a lowercase table name")
    file = Path(source.strip('"')).resolve(strict=True)
    fmt = file.suffix.lower()
    if fmt not in (".parquet", ".csv", ".json", ".jsonl", ".xlsx") or not file.is_file():
        raise ValueError("Choose CSV, Parquet, JSON, JSONL or XLSX")
    cfg = read(root)
    folder = inside(root, "data/raw")
    folder.mkdir(exist_ok=True, parents=True)
    import hashlib

    with file.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()[:16]
    target = folder / f"{alias}-{digest}.parquet"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            out = Path(tmp) / "load.parquet"
            if fmt == ".xlsx":
                import pandas as pd

                pd.read_excel(file).to_parquet(out, index=False)
            else:
                with connect(root, views=False) as db:
                    reader = {".csv": db.read_csv, ".parquet": db.read_parquet}.get(
                        fmt, db.read_json
                    )
                    reader(str(file)).write_parquet(str(out))
            out.replace(target)
    cfg.setdefault("sources", {})[alias] = target.relative_to(root).as_posix()
    manifest = root / "project.yml"
    with tempfile.NamedTemporaryFile(mode="w", dir=root, encoding="utf-8", delete=False) as tmp:
        yaml.safe_dump(cfg, tmp, sort_keys=False)
    Path(tmp.name).replace(manifest)
    print("Registered", alias, target)


def execute(root, action, file=None, selection=False):
    cfg = read(root)
    steps = cfg["steps"]
    if (root / "data/.publishing").exists():
        raise ValueError("Check interrupted publication first")
    inside(root, "results").mkdir(exist_ok=True)
    env = dict(
        os.environ,
        PYTHONPATH=str(ROOT),
        PYTHONUTF8="1",
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    python = Path(sys.executable)
    private = inside(root, ".venv")
    if private.exists():
        python = private / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

    def process(*args):
        subprocess.run([str(python), *args], cwd=root, env=env, check=True)

    if action == "all":
        allowed = set(FILES) - {"dashboard"} | {"quality", "profile"}
        for step in cfg["workflow"]:
            if step not in allowed or not (
                steps.get(step) or step == "profile" or (step == "quality" and cfg.get("quality"))
            ):
                raise ValueError(f"Invalid or missing workflow step: {step}")
        if not cfg["workflow"]:
            print("No workflow configured in project.yml")
        for step in cfg["workflow"]:
            print("Running", step, flush=True)
            execute(root, step)
        return
    if action == "sync":
        if root.parent == ROOT / "examples":
            raise ValueError("Examples use the shared environment.")
        if not (root / "pyproject.toml").exists():
            shutil.copyfile(ROOT / "pyproject.toml", root / "pyproject.toml")
            shutil.copyfile(ROOT / "uv.lock", root / "uv.lock")
        subprocess.run(
            ["uv", "sync", "--managed-python", "--python", "3.12", "--locked", "--no-build"],
            cwd=root,
            check=True,
            env={
                k: v for k, v in env.items() if k not in ("UV_PROJECT_ENVIRONMENT", "VIRTUAL_ENV")
            },
        )
        return
    if action == "lint":
        return process("-m", "ruff", "check", ".")
    if action == "profile" or (action == "quality" and cfg.get("quality")):
        with connect(root) as db:
            if action == "profile":
                for name in cfg.get("sources", {}):
                    if name in db.sql("show tables").df().name.tolist():
                        print(name)
                        db.sql(f'SUMMARIZE SELECT * FROM "{name}"').show()
                    else:
                        print("Pending source:", name)
            else:
                for rule in cfg["quality"]:
                    parts = db.extract_statements(rule)
                    if (
                        len(parts) != 1
                        or parts[0].type.name != "SELECT"
                        or db.execute(parts[0]).fetchmany(2) != [(True,)]
                    ):
                        raise ValueError(f"Quality rule failed: {rule}")
                print("PASS Data Quality", len(cfg["quality"]))
        return
    if action == "export":
        source = inside(root, "results/last.csv")
        if not source.exists():
            raise ValueError("Run SQL first")
        with connect(root, views=False) as db:
            db.read_csv(str(source), header=True, all_varchar=True).write_parquet(
                str(root / "results/last.parquet")
            )
        print(root / "results/last.parquet")
        return
    if file:
        path = inside(root, Path(file) if Path(file).is_absolute() else file)
    elif action in steps:
        path = inside(root, steps[action])
    else:
        print(f"Skipped {action}: not configured in {root / 'project.yml'}")
        return
    if not path.exists():
        raise ValueError(f"Missing {path}")
    if action == "sql":
        sql = os.getenv("DS_SQL_SELECTION", "") if selection else ""
        if selection and not sql.strip():
            raise ValueError("Highlight one statement first")
        old = Path.cwd()
        try:
            os.chdir(root)
            return run(path, sql, root)
        finally:
            os.chdir(old)
    elif action == "dbt":
        process("-m", "studio.dbt_build", str(path))
    elif action == "test":
        process("-m", "pytest", "-q", str(path))
    elif action == "dashboard":
        process(
            "-m",
            "streamlit",
            "run",
            str(path),
            "--server.address=127.0.0.1",
            "--server.port=8501",
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
            "--server.fileWatcherType=none",
        )
    elif action == "notebook":
        process("-m", "studio.book", str(path))
    else:
        if path.suffix != ".py":
            raise ValueError("Select a Python script")
        process(str(path))
