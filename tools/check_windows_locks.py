"""Windows CI probe. Use actual OS handles on a disposable synthetic sample."""

import hashlib
import sys
import tempfile
from pathlib import Path

from examples.energy import pipeline, quality
from studio import query


def snapshot(root):
    return {
        file.relative_to(root): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in root.rglob("*")
        if file.is_file()
    }


def check_lock(root, target, operation):
    before = snapshot(root)
    # Windows CRT binary readers share reads and writes, but deny deletion / replacement.
    with target.open("rb") as reader:
        reader.read(1)
        try:
            operation()
        except PermissionError as exc:
            if "Close the app using this file" not in str(exc) or target.name not in str(exc):
                raise
        else:
            raise RuntimeError(f"Expected Windows to prevent replacement of {target.name}")
    if snapshot(root) != before:
        raise RuntimeError("Lock failure changed output files")
    print(f"PASS  Windows open handle preserved previous data for {target.name}")


def main():
    if sys.platform != "win32":
        raise SystemExit("NEEDS-DEVICE-CHECK | Run on Windows with the uv-managed environment.")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        pipeline.build(8, 3, root)
        check_lock(root, root / "data/gold/FactDaily.parquet", lambda: pipeline.build(17, 4, root))
        print(quality.check(root))
        pipeline.build(17, 4, root)
        print(quality.check(root))
        file = root / "demo.sql"
        file.write_text("SELECT 1 AS n", encoding="utf-8")
        query.run(file, root=root)
        check_lock(root, root / "results/last.csv", lambda: query.run(file, "SELECT 2", root))
        query.run(file, "SELECT 2", root)


if __name__ == "__main__":
    main()
