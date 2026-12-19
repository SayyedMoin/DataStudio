import json
import subprocess
from pathlib import Path
from urllib.parse import unquote

import pyarrow.parquet as pq
import pytest

import doctor
from studio import guard, pipeline, quality, query
from studio.config import ROOT, connect
from tools.profile import rendered


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def test_empty_index_and_untracked_files(tmp_path):
    git(tmp_path, "init", "-q")
    with pytest.raises(guard.EmptyScan, match="0 files checked"):
        guard.tracked_secrets(tmp_path)
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    danger = tmp_path / "notes and experiments.txt"
    danger.write_text("draft")
    assert "0 indexed, 2 worktree" in guard.tracked_secrets(tmp_path)
    danger.write_text("access_token" + "=" + "A" * 35)
    with pytest.raises(RuntimeError, match="worktree") as err:
        guard.tracked_secrets(tmp_path)
    assert "A" * 35 not in str(err.value)
    danger.unlink()
    folder = tmp_path / "analyses"
    folder.mkdir()
    (folder / "draft.py").write_text("draft")
    assert "1 worktree" in guard.tracked_secrets(tmp_path)
    git(tmp_path, "add", "-f", "analyses/draft.py")
    with pytest.raises(RuntimeError, match="private path"):
        guard.tracked_secrets(tmp_path, index_only=True)


def test_dirty_notebook_staged_then_cleaned_on_disk(tmp_path):
    git(tmp_path, "init", "-q")
    file = tmp_path / "work.ipynb"
    clean = (ROOT / "templates/explore.ipynb").read_bytes()
    book = json.loads(clean)
    cell = next(c for c in book["cells"] if c["cell_type"] == "code")
    cell["outputs"] = [dict(output_type="stream", name="stdout", text="demo")]
    file.write_text(json.dumps(book))
    git(tmp_path, "add", "work.ipynb")
    file.write_bytes(clean)
    with pytest.raises(RuntimeError, match="clear notebook"):
        guard.tracked_secrets(tmp_path, index_only=True)
    git(tmp_path, "add", "work.ipynb")
    assert "1 indexed" in guard.tracked_secrets(tmp_path, index_only=True)
    cell["outputs"] = []
    cell["execution_count"] = 1
    assert guard.reason("file.ipynb", json.dumps(book).encode())
    cell["execution_count"] = None
    cell["source"] = ["api_key" + "=" + "TEST" * 6]
    assert "credential" in guard.reason("file.ipynb", json.dumps(book).encode())


def test_advisories_are_nonfatal(monkeypatch, capsys):
    def missing(*args):
        raise RuntimeError("flag disabled")

    def empty():
        raise guard.EmptyScan("0 files checked")

    for name in [
        "check_runtime",
        "check_pins",
        "path_length",
        "windows_build",
        "test_db",
        "test_pytest",
        "microsoft_product",
    ]:
        monkeypatch.setattr(doctor, name, lambda *args: "ok")
    monkeypatch.setattr(doctor, "tracked_secrets", empty)
    monkeypatch.setattr(doctor, "ram_gib", lambda: 8)
    monkeypatch.setattr(doctor, "long_paths", missing)
    monkeypatch.setattr(doctor, "code_path", lambda: Path("code.cmd"))

    def stub(args):
        if "--list-extensions" in args:
            assert args[-1] == "DataStudio 1"
            raise RuntimeError("missing profile")
        return "1.147.0"

    monkeypatch.setattr(doctor, "command", stub)
    assert doctor.main(profile="DataStudio 1") == 0
    report = capsys.readouterr().out
    assert "WARN  Long paths" in report and "WARN  Core extensions | Profile not found" in report
    assert "WARN  Git secrets | 0 files checked" in report
    assert "PASS  pytest" in report and "FAIL  " not in report
    monkeypatch.setattr(doctor, "command", lambda args: "\n".join(doctor.MANIFEST["core"]))
    assert "DataStudio 1" in doctor.extensions("DataStudio 1")


def snapshots(base):
    return {p.relative_to(base): p.read_bytes() for p in base.rglob("*") if p.is_file()}


@pytest.mark.parametrize("phase", ["backup", "install", "summary"])
def test_lock_preserves_whole_dataset(tmp_path, monkeypatch, phase):
    pipeline.build(5, 3, tmp_path)
    old = snapshots(tmp_path)
    original = Path.replace
    fact = tmp_path / "data/gold/FactDaily.parquet"

    def locked(src, dest):
        installing = any(p.startswith(".stage-") for p in src.parts)
        if (phase == "backup" and src == fact) or (
            installing
            and (
                (phase == "install" and dest == fact)
                or (phase == "summary" and dest.name == "run.json")
            )
        ):
            raise PermissionError("simulation")
        return original(src, dest)

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(PermissionError, match="Close the app using this file"):
        pipeline.build(11, 5, tmp_path)
    assert snapshots(tmp_path) == old
    assert "PASS" in quality.check(tmp_path)


def test_second_lock_retains_backups_and_blocks_reader(tmp_path, monkeypatch):
    pipeline.build(4, 2, tmp_path)
    original = Path.replace
    old = tmp_path / "data/gold/DimMeter.parquet"
    saved = old.read_bytes()

    def locked(src, dest):
        if dest == old and ".publishing" in src.parts:
            raise PermissionError("rollback lock")
        if dest.name == "run.json" and ".publishing" not in dest.parts:
            raise PermissionError("first lock")
        return original(src, dest)

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(RuntimeError, match="Rollback incomplete"):
        pipeline.build(8, 2, tmp_path)
    assert (tmp_path / "data/.publishing/gold/DimMeter.parquet").read_bytes() == saved
    with pytest.raises(RuntimeError, match="interrupted"):
        connect(tmp_path)
    with pytest.raises(RuntimeError, match="interrupted"):
        pipeline.build(4, 2, tmp_path)


def test_csv_lock_message_and_prior_result(tmp_path, monkeypatch):
    result = tmp_path / "results/last.csv"
    file = tmp_path / "demo.sql"
    file.write_text("SELECT 1")
    query.run(file, root=tmp_path)
    old = result.read_bytes()
    original = Path.replace

    def locked(src, dest):
        if dest == result:
            raise PermissionError("Excel simulation")
        return original(src, dest)

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(PermissionError, match="Close the app using this file.*last.csv") as error:
        query.run(file, "SELECT 2", tmp_path)
    assert "Build sample" not in str(error.value)
    assert result.read_bytes() == old
    assert list(result.parent.iterdir()) == [result]


def test_quality_detects_corrupt_fact_without_repair(tmp_path):
    pipeline.build(50, 3, tmp_path)
    assert "150 meter-days" in quality.check(tmp_path)
    f = tmp_path / "data/gold/FactDaily.parquet"
    table = pq.read_table(f)
    pq.write_table(table.set_column(3, "observed_kwh", table["billed_kwh"]), f)
    old = snapshots(tmp_path)
    with pytest.raises(ValueError, match="Gold totals"):
        quality.check(tmp_path)
    assert snapshots(tmp_path) == old


def test_workspace_debug_snippets_tasks_and_links():
    resources = rendered()
    tasks = {t["label"]: t for t in resources[".vscode/tasks.json"]["tasks"]}
    task = tasks["DS: Run Everything"]
    assert task["dependsOrder"] == "sequence"
    assert [tasks[name]["args"][1] for name in task["dependsOn"]] == [
        "studio.pipeline",
        "studio.dbt_build",
        "studio.quality",
    ]
    assert task["args"] == ["-m", "pytest", "-q"]
    for config in resources[".vscode/launch.json"]["configurations"]:
        assert config["type"] == "debugpy" and config["name"] in tasks
        assert config["windows"]["python"].endswith(r".venv\Scripts\python.exe")
        assert config["module"] == tasks[config["name"]]["args"][1]
    snippets = resources[".vscode/datastudio.code-snippets"]
    assert {s["scope"] for s in snippets.values()} == {"sql", "python"}
    links = (
        (ROOT / "README.md")
        .read_text(encoding="utf-8")
        .split("command:workbench.action.tasks.runTask?")[1:]
    )
    assert links
    for part in links:
        args = json.loads(unquote(part.split(")")[0]))
        assert len(args) == 1 and args[0] in tasks
