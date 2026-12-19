"""Guard staged snapshots, ordinary working files and notebook output without printing contents."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 8 * 1024 * 1024
PRIVATE = re.compile(
    r"(^|/)(?:\.env(?:\..+)?|credentials[^/]*\.json|service-account[^/]*\.json|"
    r"token\.json|id_(?:rsa|ed25519)|secrets\.toml|[^/]+\.(?:pem|pfx|p12|key|kdbx|csv|tsv|"
    r"parquet|xlsx?|pbix|pbit|duckdb|jsonl|arrow|feather|sqlite3?|joblib|pkl))$|"
    r"(^|/)(?:projects|\.ds|analyses|data|results|\.venv|\.pbi)(/|$)",
    re.I,
)
CREDENTIAL_PATTERN = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    rb"(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{20,}|"
    rb"AKIA[A-Z0-9]{16}|"
    rb"(?im:^[ \t]*[\"']?(?:api[_-]?key|client_secret|password|access_token|secret|token)[\"']?"
    rb"\s*[:=]\s*[\"']?[A-Za-z0-9_./+=-]{8,})"
)


class EmptyScan(RuntimeError):
    pass


def git(root, *args, stdin=None):
    return subprocess.check_output(["git", *args], cwd=root, input=stdin)


def reason(name, content):
    if name != ".env.example" and PRIVATE.search(name):
        return "private path"
    if CREDENTIAL_PATTERN.search(content):
        return "possible credential"
    if name.lower().endswith(".ipynb"):
        try:
            book = json.loads(content)
            if book.get("metadata", {}).get("widgets") or any(
                c.get("outputs") or c.get("attachments") or c.get("execution_count") is not None
                for c in book["cells"]
            ):
                return "clear notebook outputs, execution counts, attachments and widgets"
            for cell in book["cells"]:
                source = cell["source"]
                text = source if isinstance(source, str) else "".join(source)
                if CREDENTIAL_PATTERN.search(text.encode()):
                    return "possible credential in notebook"
        except (ValueError, KeyError, AttributeError, TypeError):
            return "invalid notebook"
    return None


def tracked_secrets(root=ROOT, *, index_only=False):
    """Check staged blobs independently so clean working copies cannot hide staged changes."""
    root = Path(root)
    if not (root / ".git").exists():
        raise RuntimeError("No Git checkout at this root. For ZIP copies, run git init -b main.")
    issues = []
    index = {}
    records = git(root, "ls-files", "--stage", "-z").split(b"\0")
    for row in filter(None, records):
        meta, raw = row.split(b"\t", 1)
        mode, blob, stage = meta.split()
        name = os.fsdecode(raw)
        if stage != b"0" or mode not in (b"100644", b"100755"):
            issues.append((name, "index conflict or non-regular file"))
            continue
        index[name] = blob

    def inspect(name, source, content):
        problem = reason(name, content)
        if problem:
            issues.append((name, source + " / " + problem))

    if index:
        # Batch checks avoid one git process per path on Windows.
        entries = list(index.items())
        query = b"\n".join(index.values()) + b"\n"
        sizes = git(root, "cat-file", "--batch-check", stdin=query).splitlines()
        if len(sizes) != len(entries):
            raise RuntimeError("Cannot enumerate staged objects")
        batch = []
        total = 0

        def check_batch(items):
            from io import BytesIO

            stream = BytesIO(
                git(root, "cat-file", "--batch", stdin=b"".join(h + b"\n" for _, h in items))
            )
            for name, oid in items:
                sha, kind, length = stream.readline().split()
                if sha != oid or kind != b"blob":
                    raise RuntimeError("Unexpected staged object")
                payload = stream.read(int(length))
                if len(payload) != int(length) or stream.read(1) != b"\n":
                    raise RuntimeError("Truncated staged object")
                inspect(name, "index", payload)

        for (name, oid), line in zip(entries, sizes, strict=True):
            fields = line.split()
            if len(fields) != 3 or fields[1] != b"blob" or int(fields[2]) > MAX_BYTES:
                issues.append((name, "unreadable or larger than 8 MiB in index"))
                continue
            if batch and total + int(fields[2]) > MAX_BYTES:
                check_batch(batch)
                batch = []
                total = 0
            batch.append((name, oid))
            total += int(fields[2])
        if batch:
            check_batch(batch)
    working = 0
    if not index_only:
        paths = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(
            b"\0"
        )
        for raw in sorted(set(filter(None, paths))):
            name = os.fsdecode(raw)
            path = root / name
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                issues.append((name, "linked file"))
                continue
            if not path.exists() and name in index:
                continue
            if not path.is_file() or path.stat().st_size > MAX_BYTES:
                issues.append((name, "unreadable or larger than 8 MiB on disk"))
                continue
            inspect(name, "worktree", path.read_bytes())
            working += 1
    if issues:
        brief = ", ".join(f"{ascii(n)} ({why})" for n, why in issues[:5])
        raise RuntimeError(f"{len(issues)} suspicious file snapshot(s), contents withheld: {brief}")
    if not index and not working:
        raise EmptyScan("0 files checked. Open the repository root and add source files to scan.")
    return f"{len(index)} indexed, {working} worktree snapshots checked (heuristic only)"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--index-only", action="store_true")
    try:
        print(tracked_secrets(index_only=parser.parse_args().index_only))
    except EmptyScan as exc:
        print(f"WARN {exc}")
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        sys.exit(1)
