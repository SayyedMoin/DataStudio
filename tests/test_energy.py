import hashlib
import json
import re

import pyarrow.parquet as pq
import pytest

from examples.energy import pipeline
from examples.energy.config import ROOT, connect
from examples.energy.forecast import evaluate
from studio.config import settings


def fingerprint(root):
    return {
        f.relative_to(root): hashlib.sha256(f.read_bytes()).digest()
        for f in root.rglob("*")
        if f.is_file()
    }


def test_layers_and_repeat(tmp_path):
    root = tmp_path / "meter's lab"
    out = pipeline.build(50, 5, root)
    assert out["base_rows"] - out["duplicates_removed"] == out["silver_rows"]
    assert out["gold_rows"] == 250
    assert out["corrections_applied"] > 0 and out["duplicates_removed"] > 0
    assert out["replay_changes"] == 0 and out["identical_after_replay"]
    assert set(out["status_counts"]) == {"OK", "Check billing", "Recover readings"}
    before = fingerprint(root)
    assert pipeline.build(50, 5, root) == out
    assert fingerprint(root) == before
    assert json.loads((root / "data/run.json").read_text()) == out
    with connect(root) as db:
        assert db.execute(
            "select count(*) from daily where missing_slots>0 and abs_gap_gbp is not null"
        ).fetchone() == (0,)
        assert db.execute(
            "select count(*) from daily anti join meters using(meter_id)"
        ).fetchone() == (0,)
        assert db.execute("select count(*) from readings").fetchone()[0] == out["silver_rows"]
        assert len(db.execute((ROOT / "sql/explore.sql").read_text()).fetchall()) == 3
    for table in ("DimMeter", "FactDaily"):
        text = (ROOT / f"powerbi/definition/tables/{table}.tmdl").read_text(encoding="utf-8")
        columns = re.findall(r"(?m)^\s*sourceColumn:\s*(\w+)", text)
        assert columns == pq.read_schema(root / f"data/gold/{table}.parquet").names


def test_replay_stale_and_conflict(tmp_path):
    with connect(tmp_path, views=False) as db:
        db.execute(
            "CREATE TABLE base AS SELECT 1 meter_id, DATE '2026-01-01' day_utc, 2 slot, 1 revision, 100 wh"
        )
        db.execute("CREATE TABLE clean AS SELECT * FROM base LIMIT 0")
        db.execute(
            "CREATE TABLE corrections AS SELECT * REPLACE (2 AS revision,95 AS wh) FROM base"
        )
        assert pipeline.apply_batch(db, "base") == 1
        assert pipeline.apply_batch(db, "corrections") == 1
        assert pipeline.apply_batch(db, "corrections") == pipeline.apply_batch(db, "base") == 0
        db.execute("update corrections set wh=90")
        with pytest.raises(ValueError, match="Conflicting"):
            pipeline.apply_batch(db, "corrections")
        assert db.execute("select wh,revision from clean").fetchall() == [(95, 2)]
        db.execute("insert into base select * replace (99 as wh) from base")
        with pytest.raises(ValueError, match="Conflicting"):
            pipeline.apply_batch(db, "base")


def test_failed_stage_keeps_previous_gold(tmp_path, monkeypatch):
    pipeline.build(3, 2, tmp_path)
    old = fingerprint(tmp_path)
    monkeypatch.setattr(pipeline, "same_rows", lambda *args: False)
    with pytest.raises(ValueError, match="Replay"):
        pipeline.build(10, 4, tmp_path)
    assert old == fingerprint(tmp_path)


def test_scale_and_minimum(tmp_path):
    for pair in [(1, 0), (0, 1), (1, 32)]:
        with pytest.raises(ValueError):
            pipeline.build(*pair, root=tmp_path)
    assert pipeline.build(1, 1, tmp_path)["silver_rows"] == 48


def test_time_split(tmp_path):
    pipeline.build(12, 30, tmp_path)
    report = evaluate(tmp_path)
    assert report["train_through"] == "2026-01-23"
    assert report["test_from"] == "2026-01-24"
    assert report["test_meter_days"] == 84
    assert report["weekly_baseline_mae_kwh"] > 0 and report["ridge_mae_kwh"] >= 0


def test_resource_policy(tmp_path, monkeypatch):
    for name in ["DUCKDB_THREADS", "DUCKDB_MEMORY_LIMIT"]:
        monkeypatch.delenv(name, raising=False)
    assert settings(tmp_path) == {"threads": 2, "memory_limit": "2GB"}
    (tmp_path / ".env").write_text("DUCKDB_THREADS=1\nDUCKDB_MEMORY_LIMIT=640MB\n")
    with connect(tmp_path) as db:
        assert db.execute("select current_setting('threads')").fetchone() == (1,)
    assert settings(tmp_path)["memory_limit"] == "640MB"
    monkeypatch.setenv("DUCKDB_MEMORY_LIMIT", "oops")
    with pytest.raises(ValueError):
        connect(tmp_path)
