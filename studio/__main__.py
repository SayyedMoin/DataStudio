"""DataStudio CLI."""

import argparse
import subprocess
import sys

import duckdb
import yaml

from studio import analysis
from studio.config import settings
from studio.workbench import (
    ACTIVE,
    ROOT,
    TEMPLATES,
    current,
    execute,
    ingest,
    new,
    read,
    use,
)


def main():
    cli = argparse.ArgumentParser(prog="ds")
    cli.add_argument(
        "--project", help="Temporary project override. Prefix bundled examples with @."
    )
    sub = cli.add_subparsers(dest="action", required=True)
    make = sub.add_parser("new")
    make.add_argument("name")
    make.add_argument("--template", choices=TEMPLATES, default="analytics")
    make.add_argument(
        "--compute",
        choices=["local", "colab", "fabric", "databricks"],
        default="local",
        help="Preferred notebook provider. CLI jobs run locally.",
    )
    for name in ("use", "analysis"):
        sub.add_parser(name).add_argument("name")
    imp = sub.add_parser("import")
    imp.add_argument("file")
    imp.add_argument("--as", dest="alias", default="dataset")
    for name in ("sql", "python", "notebook"):
        p = sub.add_parser(name)
        p.add_argument("file", nargs="?" if name != "python" else None)
        if name == "sql":
            p.add_argument("--selection", action="store_true")
    sub.add_parser("dashboard").add_argument("--server.address", choices=["127.0.0.1"])
    for name in (
        "list",
        "status",
        "all",
        "build",
        "dbt",
        "quality",
        "profile",
        "train",
        "test",
        "lint",
        "sync",
        "export",
        "agent",
        "doctor",
    ):
        sub.add_parser(name)
    a = cli.parse_args()
    try:
        if a.action == "new":
            return new(a.name, a.template, a.compute)
        if a.action == "use":
            return use(a.name)
        if a.action == "doctor":
            return subprocess.run([sys.executable, "-B", ROOT / "doctor.py"]).check_returncode()
        if a.action == "list":
            for folder, prefix in [("projects", ""), ("examples", "@")]:
                for f in sorted((ROOT / folder).glob("*/project.yml")):
                    print(prefix + f.parent.name)
            print("Active:", ACTIVE.read_text().strip() if ACTIVE.is_file() else "(none)")
            return
        root = current(a.project)
        print("Project:", root, flush=True)
        if a.action == "status":
            print(yaml.safe_dump(read(root), sort_keys=False), settings(root))
            return
        if a.action == "analysis":
            return print(analysis.create(a.name, root))
        if a.action == "import":
            return ingest(root, a.file, a.alias)
        execute(root, a.action, getattr(a, "file", None), getattr(a, "selection", False))
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)
    except (
        ValueError,
        OSError,
        RuntimeError,
        KeyError,
        TypeError,
        duckdb.Error,
        yaml.YAMLError,
    ) as e:
        cli.error(str(e))


if __name__ == "__main__":
    main()
