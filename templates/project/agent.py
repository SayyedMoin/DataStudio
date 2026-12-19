"""Offline tool dispatch starter. No provider credentials or remote calls."""

from pathlib import Path

from studio.config import connect

with connect(Path(__file__).resolve().parent) as db:
    tools = {"count": "select count(*) from dataset", "schema": "describe dataset"}
    for name, sql in tools.items():
        print(name, db.sql(sql).fetchall())
