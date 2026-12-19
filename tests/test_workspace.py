import csv
import json
import os
import shutil
import subprocess
import sys
import tomllib
from importlib.metadata import version

import nbformat
import pytest
import yaml

import doctor
from studio.analysis import create
from studio.config import ROOT
from studio.query import run
from tools.profile import rendered


def test_sql_preview_export_and_selection(tmp_path, capsys):
    file = tmp_path / "a query.sql"
    file.write_text("SELECT i FROM range(10121) t(i) ORDER BY i;")
    result = tmp_path / "results/last.csv"
    assert run(file, root=tmp_path) == 10121
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 503 and "Preview 500 of 10,121" in lines[-1]
    with result.open(newline="", encoding="utf-8") as f:
        assert len(list(csv.reader(f))) == 10122
    assert run(file, "-- comment\nSELECT 'a & b, c' AS item, '£' AS unit;", tmp_path) == 1
    with result.open(newline="", encoding="utf-8") as f:
        assert list(csv.reader(f))[1] == ["a & b, c", "£"]
    old = result.read_bytes()
    for sql in ["select 1; select 2", "delete from daily", "-- no SQL"]:
        with pytest.raises(ValueError):
            run(file, sql, tmp_path)
    assert result.read_bytes() == old


def test_new_analysis_preserves_edits(tmp_path):
    shutil.copytree(ROOT / "templates", tmp_path / "templates")
    dest = create("retail-demand", tmp_path)
    assert {p.name for p in dest.iterdir()} == {"query.sql", "explore.ipynb", "brief.md"}
    (dest / "brief.md").write_text("My draft")
    (dest / "query.sql").unlink()
    create("retail-demand", tmp_path)
    assert (dest / "brief.md").read_text() == "My draft" and (dest / "query.sql").exists()
    for bad in ("con", "lpt1", "aux", "bad.", "two words", "..", "../escape", r"C:\oops", ""):
        with pytest.raises(ValueError):
            create(bad, tmp_path)


def test_vscode_contract():
    outputs = rendered()
    for name, obj in outputs.items():
        assert json.loads((ROOT / name).read_text(encoding="utf-8")) == obj
    tasks = outputs[".vscode/tasks.json"]["tasks"]
    labels = {t["label"] for t in tasks}
    assert len(labels) == len(tasks)
    for t in tasks:
        assert t["label"].startswith("DS: ") and t["type"] == "process"
        assert t["options"]["env"]["PYTHONUTF8"] == "1"
        assert t["windows"]["command"].endswith(r".venv\Scripts\python.exe")
        if t.get("isBackground"):
            assert t["problemMatcher"] == [] and "--server.address=127.0.0.1" in t["args"]
    assert any(t["isBackground"] for t in tasks if "Streamlit" in t["label"])
    p = outputs["DataStudio.code-profile"]
    assert len(doctor.MANIFEST["core"]) == 12
    assert [x["identifier"]["id"] for x in json.loads(p["extensions"])] == doctor.MANIFEST["core"]
    assert len(set(doctor.MANIFEST["optional"] + doctor.MANIFEST["heavy"])) == 8
    keys = json.loads(json.loads(p["keybindings"])["keybindings"])
    assert all(k["args"] in labels for k in keys)
    assert sum(k["key"] == "ctrl+alt+enter" for k in keys) == 2
    assert json.loads(json.loads(p["settings"])["settings"])["workbench.startupEditor"] == "readme"
    assert "workbench.startupEditor" not in json.loads((ROOT / ".vscode/settings.json").read_text())
    assert json.loads(json.loads(p["snippets"])["snippets"]["datastudio.code-snippets"])
    assert not list(ROOT.glob("*.vsix"))


def test_pins_and_workflow():
    assert sys.version_info[:2] == (3, 12)
    assert (ROOT / ".python-version").read_text().strip() == "3.12"
    dependencies = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["dependencies"]
    for pin in dependencies:
        name, expected = pin.split("==")
        assert version(name) == expected
    workflow = yaml.safe_load((ROOT / ".github/workflows/tests.yml").read_text())
    assert any("pytest" in step.get("run", "") for step in workflow["jobs"]["checks"]["steps"])


def test_notebook_contract():
    for f in [*ROOT.glob("notebooks/*.ipynb"), ROOT / "templates/explore.ipynb"]:
        book = nbformat.read(f, as_version=4)
        nbformat.validate(book)
        for cell in book.cells:
            if cell.cell_type == "code":
                assert not cell.outputs
                compile(cell.source, str(f), "exec")
            else:
                assert "VERIFIED" in cell.source or "NEEDS-DEVICE-CHECK" in cell.source


def test_version_and_identity(tmp_path):
    assert doctor.code_version("1.147.0\nbuild\nx64") == "1.147.0"
    assert doctor.code_version("1.141.0") == "1.141.0"
    with pytest.raises(RuntimeError):
        doctor.code_version("1.140.9")
    fake = tmp_path / "bin/code.cmd"
    with pytest.raises(RuntimeError):
        doctor.microsoft_product(fake)
    product = tmp_path / "resources/app/product.json"
    product.parent.mkdir(parents=True)
    product.write_text(
        json.dumps(dict(nameShort="Code", nameLong="Visual Studio Code", applicationName="code"))
    )
    assert "metadata" in doctor.microsoft_product(fake)


def test_sensitive_index(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            env={
                k: v
                for k, v in os.environ.items()
                if k not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"}
            },
        )

    git("init", "-q")
    (tmp_path / ".env.example").write_text("DUCKDB_THREADS=2")
    git("add", ".env.example")
    assert "1 indexed" in doctor.tracked_secrets(tmp_path)
    (tmp_path / ".env").write_text("dummy")
    git("add", "-f", ".env")
    with pytest.raises(RuntimeError, match="suspicious"):
        doctor.tracked_secrets(tmp_path)
    git("rm", "--cached", "-f", ".env")
    (tmp_path / "example.txt").write_text("api_key" + "=" + "X" * 24)
    git("add", "example.txt")
    (tmp_path / "example.txt").write_text("clean worktree but staged content differs")
    with pytest.raises(RuntimeError, match="suspicious"):
        doctor.tracked_secrets(tmp_path)
