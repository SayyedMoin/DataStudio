"""One resource policy for local DuckDB, notebook, app, SQL and dbt processes."""

import os
import re
from pathlib import Path

import duckdb
from dotenv import dotenv_values

from studio.publish import ensure_idle

ROOT = Path(__file__).resolve().parents[1]


def settings(root=ROOT):
    values = dotenv_values(root / ".env", interpolate=False)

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
    if views:
        ensure_idle(root)
    db = duckdb.connect(config=settings(root))
    # This project only uses built-in local formats.
    db.execute("SET autoinstall_known_extensions=false")
    db.execute("SET autoload_known_extensions=false")
    if views:
        for name, path in {
            "daily": "gold/FactDaily.parquet",
            "meters": "gold/DimMeter.parquet",
            "readings": "silver/readings.parquet",
        }.items():
            f = root / "data" / path
            if f.is_file():
                db.read_parquet(str(f)).create_view(name)
    return db
