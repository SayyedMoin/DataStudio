import csv
import shutil

import pandas as pd
import pytest
import yaml

from studio import workbench as ds
from studio.config import ROOT, connect
from studio.guard import reason


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "templates", tmp_path / "templates")
    monkeypatch.setattr(ds, "ROOT", tmp_path)
    monkeypatch.setattr(ds, "ACTIVE", tmp_path / ".ds/active")
    return tmp_path


@pytest.mark.parametrize("kind", list(ds.TEMPLATES))
def test_templates(workspace, kind):
    ds.new("toy", kind, "local")
    root = ds.current()
    cfg = ds.read(root)
    for file in cfg["steps"].values():
        assert (root / file).exists()
    assert "energy" not in str(cfg)
    (root / "brief.md").write_text("draft")
    ds.new("toy", kind, "local")
    assert (root / "brief.md").read_text() == "draft"
    if kind == "blank":
        ds.execute(root, "all")
        ds.execute(root, "train")
        assert not (root / "data/raw/sample.csv").exists()


@pytest.mark.parametrize("fmt", ["csv", "json", "jsonl", "xlsx", "parquet"])
def test_unrelated_import(workspace, fmt):
    ds.new("retail", "analytics", "local")
    root = ds.current()
    file = workspace / ("stores demo." + fmt)
    frame = pd.DataFrame({"store": ["X", "Y"], "items": [9, 16]})
    if fmt == "csv":
        frame.to_csv(file, index=False)
    elif fmt == "xlsx":
        frame.to_excel(file, index=False)
    elif fmt == "parquet":
        frame.to_parquet(file, index=False)
    else:
        frame.to_json(file, orient="records", lines=fmt == "jsonl")
    ds.ingest(root, str(file), "dataset")
    ds.ingest(root, str(file), "dataset")
    assert len(list((root / "data/raw").glob("*.parquet"))) == 1
    (root / "query.sql").write_text("select sum(items) as items from dataset")
    ds.execute(root, "quality")
    ds.execute(root, "sql")
    with (root / "results/last.csv").open(newline="") as rows:
        assert list(csv.reader(rows)) == [["items"], ["25"]]
    ds.execute(root, "export")
    assert (root / "results/last.parquet").exists()
    ds.new("other", "analytics", "local")
    assert not (ds.current() / "results/last.csv").exists()
    with pytest.raises(ValueError, match="Outside"):
        ds.execute(ds.current(), "sql", str(root / "query.sql"))
    ds.use("retail")
    with connect(ds.current()) as db:
        assert db.execute("show tables").fetchall() == [("dataset",)]


def test_workflow_stops_and_isolation(workspace):
    with pytest.raises(ValueError):
        ds.current()
    for name in ("../escape", "nul", "con", "@example"):
        with pytest.raises(ValueError):
            ds.new(name, "analytics", "local")
    ds.new("inventory", "analytics", "local")
    root = ds.current()
    config = ds.read(root)
    config["quality"] = ["select false"]
    (root / "project.yml").write_text(yaml.safe_dump(config))
    with pytest.raises(ValueError, match="Quality rule failed"):
        ds.execute(root, "all")
    assert not (root / "results/last.csv").exists()
    assert reason("projects/demo/test.py", b"local") == "private path"
    assert reason(".ds/active", b"demo") == "private path"


def test_generic_dashboard(workspace):
    from streamlit.testing.v1 import AppTest

    ds.new("shop", "bi", "local")
    app = AppTest.from_file(str(ds.current() / "dashboard.py")).run(timeout=30)
    assert not app.exception
    assert app.metric[0].value == "4"
