"""Use this project's local dbt profile, even when invoked outside the dbt directory."""

import os

from studio.config import settings


def main(root, folder):
    cfg = settings(root)
    out = root / "results"
    out.mkdir(exist_ok=True)
    os.environ.update(
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_LOG_PATH=(out / "logs").as_posix(),
        DBT_TARGET_PATH=(out / "target").as_posix(),
        DBT_PROFILES_DIR=(folder).as_posix(),
        DS_GOLD=(root / "data/gold").as_posix(),
        DS_WAREHOUSE=(out / "analytics.duckdb").as_posix(),
        DUCKDB_THREADS=str(cfg["threads"]),
        DUCKDB_MEMORY_LIMIT=cfg["memory_limit"],
    )
    from dbt.cli.main import dbtRunner

    os.chdir(folder)
    result = dbtRunner().invoke(["build", "--profiles-dir", str(folder)])
    if not result.success:
        if result.exception:
            raise result.exception
        raise SystemExit(1)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    main(Path.cwd(), Path(sys.argv[1]))
