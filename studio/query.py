"""Run a single trusted SELECT, show at most 500 rows and stream the full CSV."""

import argparse
import csv
import os
import tempfile
from pathlib import Path

import duckdb

from studio.config import ROOT, connect

LIMIT = 500


def display(columns, rows):
    def clip(value):
        text = "NULL" if value is None else str(value)
        text = " ".join(text.split())
        return text if len(text) <= 36 else text[:33] + "..."

    matrix = [[clip(x) for x in row] for row in (columns, *rows)]
    widths = [max(map(len, col)) for col in zip(*matrix, strict=True)]
    for idx, row in enumerate(matrix):
        print(" | ".join(x.ljust(width) for x, width in zip(row, widths, strict=True)))
        if idx == 0:
            print("-+-".join("-" * n for n in widths))


def run(path, selection="", root=ROOT):
    path = Path(path)
    if path.suffix.lower() != ".sql":
        raise ValueError("Focus a saved .sql file first.")
    statement = selection if selection.strip() else path.read_text(encoding="utf-8-sig")
    result = root / "results" / "last.csv"
    result.parent.mkdir(exist_ok=True, parents=True)
    with connect(root) as con:
        parts = con.extract_statements(statement)
        if len(parts) != 1 or parts[0].type.name != "SELECT":
            raise ValueError("Use one SELECT or WITH query. Highlight just one statement.")
        cur = con.execute(parts[0])
        names = [d[0] for d in cur.description]
        preview = cur.fetchmany(LIMIT)
        count = len(preview)
        temp = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=result.parent, delete=False
        )
        temp_path = Path(temp.name)
        try:
            with temp:
                out = csv.writer(temp)
                out.writerow(names)
                out.writerows(preview)
                while rows := cur.fetchmany(2048):
                    out.writerows(rows)
                    count += len(rows)
            try:
                temp_path.replace(result)
            except PermissionError as exc:
                raise PermissionError(
                    f"Close the app using this file: {result}. Previous CSV preserved. Retry the query."
                ) from exc
        finally:
            temp_path.unlink(missing_ok=True)
    display(names, preview)
    print(f"Preview {len(preview):,} of {count:,} rows | {result}")
    return count


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("file", type=Path)
    cli.add_argument("--selection", action="store_true", help="Use DS_SQL_SELECTION from VS Code")
    args = cli.parse_args()
    selection = os.getenv("DS_SQL_SELECTION", "") if args.selection else ""
    if args.selection and not selection.strip():
        cli.error("Select a query or use DS: Run SQL file.")
    os.chdir(ROOT)
    try:
        run(args.file, selection)
    except (ValueError, OSError, RuntimeError, duckdb.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
