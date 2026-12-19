"""One resource policy for local DuckDB, notebook, app, SQL and dbt processes."""

import os
import re
from pathlib import Path

import duckdb
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def settings(root=ROOT):
    values = {
        **dotenv_values(ROOT / ".env", interpolate=False),
        **dotenv_values(root / ".env", interpolate=False),
    }

    def value(name, default):
        return os.environ.get(name, values.get(name, default) or "").strip()

    memory = value("DUCKDB_MEMORY_LIMIT", "2GB").upper()
    threads = value("DUCKDB_THREADS", "2")
    if not re.fullmatch(r"[1-9]\d*(?:MB|GB|MIB|GIB)", memory):
        raise ValueError("DUCKDB_MEMORY_LIMIT must be a positive size such as 2GB or 768MB")
    if not re.fullmatch(r"[1-9]\d?", threads):
        raise ValueError("DUCKDB_THREADS must be an integer between 1 and 99")
    return {"memory_limit": memory, "threads": int(threads)}


def connect(root=ROOT, *, views=True):
    import yaml

    root = Path(root).resolve()
    if (root / "data/.publishing").exists():
        raise RuntimeError("Refresh in progress or interrupted. Inspect the project data first.")
    db = duckdb.connect(config=settings(root))
    db.execute("SET autoinstall_known_extensions=false")
    db.execute("SET autoload_known_extensions=false")
    manifest = root / "project.yml"
    if views and manifest.is_file():
        sources = yaml.safe_load(manifest.read_text(encoding="utf-8")).get("sources", {})
        for name, relative in sources.items():
            path = (root / relative).resolve()
            if (
                not path.is_relative_to(root)
                or not re.fullmatch(r"[A-Za-z_]\w*", name)
                or any(c in relative for c in "*?[]")
            ):
                raise ValueError("Use a local source file and a simple SQL view name")
            if path.is_file():
                reader = {
                    ".csv": db.read_csv,
                    ".parquet": db.read_parquet,
                    ".json": db.read_json,
                    ".jsonl": db.read_json,
                }.get(path.suffix.lower())
                if not reader:
                    raise ValueError(f"Unsupported source {path.name}")
                reader(str(path)).create_view(name)
    return db
