"""Run with the repository uv interpreter. Never try the system interpreter as fallback."""

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

from studio.guard import EmptyScan, tracked_secrets

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "tools/extensions.json").read_text(encoding="utf-8"))


def ensure(test, message):
    if not test:
        raise RuntimeError(message)


def command(args, *, cwd=ROOT, timeout=45):
    response = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if response.returncode:
        raise RuntimeError(f"{Path(args[0]).name} exited with {response.returncode}")
    return response.stdout.strip()


def check_runtime():
    ensure(sys.version_info[:2] == (3, 12), f"Python {platform.python_version()} is not 3.12")
    ensure(Path(sys.prefix).resolve() == (ROOT / ".venv").resolve(), "Not the local .venv")
    cfg = (ROOT / ".venv/pyvenv.cfg").read_text(encoding="utf-8")
    ensure(re.search(r"^uv = ", cfg, re.M), "No uv marker in pyvenv.cfg")
    managed = Path(command(["uv", "python", "dir"])).resolve()
    ensure(
        Path(sys.base_prefix).resolve().is_relative_to(managed),
        "Base interpreter is not managed by uv",
    )
    ensure(struct.calcsize("P") == 8, "Need 64-bit Python")
    return f"uv-managed Python {platform.python_version()} x64 | {sys.executable}"


def check_pins():
    pins = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "dependencies"
    ]
    wrong = []
    for pin in pins:
        package, sep, expected = pin.partition("==")
        if not sep or version(package) != expected:
            wrong.append(pin)
    ensure(not wrong, "Missing or wrong versions: " + ", ".join(wrong))
    command(["uv", "sync", "--check", "--locked", "--managed-python", "--offline"])
    command(["uv", "pip", "check", "--python", sys.executable])
    return f"{len(pins)} direct pins, lock sync and dependency compatibility"


def code_path():
    exe = shutil.which("code.cmd") or shutil.which("code")
    ensure(exe, "code missing from PATH")
    return Path(exe)


def code_version(text):
    found = re.search(r"(?m)^(\d+)\.(\d+)\.(\d+)(?:[-\s]|$)", text)
    ensure(found, "Unexpected code --version output")
    current = tuple(map(int, found.groups()))
    ensure(current >= (1, 141, 0), f"{current} is below 1.141.0")
    return ".".join(map(str, current))


def microsoft_product(path):
    home = path.resolve().parent.parent
    candidates = [home / "resources/app/product.json", *home.glob("*/resources/app/product.json")]
    for file in candidates:
        if file.is_file():
            info = json.loads(file.read_text(encoding="utf-8-sig"))
            if (
                info.get("nameLong") == "Visual Studio Code"
                and info.get("applicationName") == "code"
                and info.get("nameShort") == "Code"
            ):
                return (
                    f"Microsoft product metadata at {file} (identity hint, not a signature check)"
                )
    raise RuntimeError("Expected Microsoft Code product metadata not found")


class Advisory(RuntimeError):
    """An unavailable optional check that must never be presented as PASS."""


def extensions(profile=None):
    name = profile or os.getenv("DS_VSCODE_PROFILE") or MANIFEST["profile"]
    if not re.fullmatch(r"[^\W_][\w .-]*", name):
        raise Advisory("Choose a simple profile name with letters, digits, spaces, dots, - or _")
    exe = code_path()
    try:
        output = command([str(exe), "--list-extensions", "--profile", name])
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        raise Advisory(f"Profile not found or CLI inventory unavailable: {name}") from exc
    if not output or "not found" in output.casefold():
        raise Advisory(f"Profile not found or empty: {name}. Check the exact name in Profiles.")
    have = {line.strip().casefold() for line in output.splitlines()}
    missing = [x for x in MANIFEST["core"] if x.casefold() not in have]
    ensure(not missing, "Missing " + ", ".join(missing))
    return f"{len(MANIFEST['core'])} IDs reported by CLI for {name}. NEEDS-DEVICE-CHECK for profile and activation"


def windows_build():
    ensure(sys.platform == "win32", "Outside Windows")
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    ) as key:

        def field(name):
            return str(winreg.QueryValueEx(key, name)[0])

        build = field("CurrentBuildNumber")
        text = (
            f"Windows {field('DisplayVersion')}, build {build}.{field('UBR')}, {platform.machine()}"
        )
    ensure(int(build) >= 22000 and platform.machine().lower() in {"amd64", "x86_64"}, text)
    return text


def long_paths():
    ensure(sys.platform == "win32", "Windows registry unavailable")
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem"
    ) as key:
        enabled = winreg.QueryValueEx(key, "LongPathsEnabled")[0]
    ensure(enabled == 1, "LongPathsEnabled is not 1")
    return "Registry flag is enabled. Individual tools may still have a 260-character limit"


def path_length(root=ROOT):
    tracked = [
        p
        for part in ["examples", "templates", "studio", "notebooks", "tools", ".vscode"]
        for p in (root / part).rglob("*")
        if p.is_file() and "target" not in p.parts
    ]
    longest = max([len(str(root)), *(len(str(p)) for p in tracked)])
    detail = f"Root {len(str(root))} chars, longest scanned source {longest}"
    ensure(longest < 260 and len(str(root)) <= 80, detail + " (conservative 80-char root budget)")
    return detail


def ram_gib():
    if os.name == "nt":

        class Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("percent", ctypes.c_uint32)] + [
                (name, ctypes.c_uint64)
                for name in (
                    "total",
                    "available",
                    "page",
                    "page_free",
                    "virt",
                    "virt_free",
                    "extended",
                )
            ]

        mem = Memory()
        mem.length = ctypes.sizeof(mem)
        ensure(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)), "Memory API failed")
        return mem.total / 2**30
    return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30


def test_db():
    from studio.config import connect, settings

    with connect(views=False) as db:
        result = db.execute(
            "select sum(i), current_setting('threads') from range(10) t(i)"
        ).fetchone()
    ensure(result == (45, settings()["threads"]), "Query or thread configuration failed")
    return f"Local query passed | {settings()}"


def test_pytest():
    output = command([sys.executable, "-m", "pytest", "-q", "--disable-warnings"], timeout=240)
    return output.splitlines()[-1]


def main(portable=False, profile=None):
    failures = 0

    def check(label, fn, hint, *, advisory=False):
        nonlocal failures
        try:
            value = fn()
            print(f"PASS  {label} | {value} | Fix if missing: {hint}")
        except Exception as exc:
            advisory = advisory or isinstance(exc, (Advisory, EmptyScan))
            if not advisory:
                failures += 1
            flag = "WARN" if advisory else "FAIL"
            print(f"{flag}  {label} | {exc} | Fix: {hint}")

    check("uv", lambda: command(["uv", "--version"]), "Run bootstrap.ps1 to install uv")
    check("Runtime", check_runtime, "Use uv-managed 3.12 in this repo .venv")
    check("Dependencies", check_pins, "Run bootstrap.ps1 and review the pinned lock")
    check("Git", lambda: command(["git", "--version"]), "Install Git and restart the terminal")
    check("Paths", path_length, r"Use C:\ds and short project names")
    check(
        "Git secrets",
        tracked_secrets,
        "Initialize Git if missing. Unstage private files and rotate exposed secrets",
    )
    if not portable:
        check(
            "VS Code >=1.141",
            lambda: code_version(command([str(code_path()), "--version"])),
            "Install current Microsoft VS Code and enable its CLI",
        )
        check(
            "Microsoft build",
            lambda: microsoft_product(code_path()),
            "Use the Microsoft build and verify its installation",
        )
        check(
            "Core extensions",
            lambda: extensions(profile),
            "Import the profile first. Use -ProfileName for another name. For missing IDs use bootstrap.ps1 -InstallExtensions",
        )
        check("Windows build", windows_build, "Verify Windows 11 x64 with winver")
        check(
            "Long paths",
            long_paths,
            r"Keep C:\ds short. No registry change is needed for this check",
            advisory=True,
        )
    else:
        print(
            "NEEDS-DEVICE-CHECK  Skipped Windows, registry, VS Code and extensions in portable mode"
        )
    print(
        "NEEDS-DEVICE-CHECK  Codex sandbox support | Verify a harmless read in the signed-in Windows panel"
    )

    def memory():
        amount = ram_gib()
        ensure(amount >= 12, f"{amount:.1f} GiB available hardware (<12 GiB)")
        return f"{amount:.1f} GiB physical RAM"

    check("Physical RAM", memory, "Run workloads in sequence. See docs/MEMORY.md", advisory=True)
    check("DuckDB", test_db, "Restore .env defaults and sync dependencies")
    check(
        "pytest",
        test_pytest,
        "Run .venv\\Scripts\\python.exe -m pytest -x to see the first failure",
    )
    return int(failures > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--portable", action="store_true", help="Omit desktop and Windows checks")
    parser.add_argument("--profile", help="Exact imported VS Code profile name")
    args = parser.parse_args()
    sys.exit(main(args.portable, args.profile))
