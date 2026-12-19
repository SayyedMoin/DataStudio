from pathlib import Path

import pytest

import doctor
from studio.config import ROOT


def test_documentation_labels():
    pages = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("templates/*.md")]
    for page in pages:
        code = False
        for n, raw in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if line.startswith("~~~"):
                code = not code
                continue
            if code or not line or line.startswith("#"):
                continue
            if line.startswith("|") and ("Status" in line or line.startswith("| ---")):
                continue
            assert "VERIFIED" in line or "NEEDS-DEVICE-CHECK" in line, (page, n)
        assert not code


def test_cli_inventory_and_missing_extension(monkeypatch):
    monkeypatch.setattr(doctor, "code_path", lambda: Path("code.cmd"))
    ids = [x.lower() for x in doctor.MANIFEST["core"]]

    def listing(args):
        assert args[1:] == ["--list-extensions", "--profile", "DataStudio"]
        return "\n".join(ids)

    monkeypatch.setattr(doctor, "command", listing)
    assert "12 IDs" in doctor.extensions()
    ids.pop()
    with pytest.raises(RuntimeError, match="Missing"):
        doctor.extensions()


def test_portable_memory_warning(monkeypatch, capsys):
    # Isolate the CLI report from the host and avoid recursive pytest.
    for name in [
        "check_runtime",
        "check_pins",
        "path_length",
        "tracked_secrets",
        "test_db",
        "test_pytest",
    ]:
        monkeypatch.setattr(doctor, name, lambda: "fixture")
    monkeypatch.setattr(doctor, "command", lambda args: "fixture")
    monkeypatch.setattr(doctor, "ram_gib", lambda: 8.0)
    assert doctor.main(portable=True) == 0
    report = capsys.readouterr().out
    assert "WARN  Physical RAM" in report and "NEEDS-DEVICE-CHECK  Codex" in report
    monkeypatch.setattr(doctor, "ram_gib", lambda: 12.0)
    assert doctor.main(portable=True) == 0
    assert "PASS  Physical RAM" in capsys.readouterr().out
