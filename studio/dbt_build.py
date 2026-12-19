"""Use this project's local dbt profile, even when invoked outside the dbt directory."""

import os

from studio.config import ROOT, settings
from studio.publish import ensure_idle


def main():
    ensure_idle(ROOT)
    cfg = settings()
    if not (ROOT / "data/gold/FactDaily.parquet").is_file():
        raise SystemExit("Run DS: Build energy data first.")
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    os.environ.update(
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_LOG_PATH=(out / "logs").as_posix(),
        DBT_TARGET_PATH=(out / "target").as_posix(),
        DBT_PROFILES_DIR=(ROOT / "dbt").as_posix(),
        DS_GOLD=(ROOT / "data/gold").as_posix(),
        DS_WAREHOUSE=(out / "analytics.duckdb").as_posix(),
        DUCKDB_THREADS=str(cfg["threads"]),
        DUCKDB_MEMORY_LIMIT=cfg["memory_limit"],
    )
    from dbt.cli.main import dbtRunner

    os.chdir(ROOT / "dbt")
    result = dbtRunner().invoke(["build", "--profiles-dir", str(ROOT / "dbt")])
    if not result.success:
        if result.exception:
            raise result.exception
        raise SystemExit(1)


if __name__ == "__main__":
    main()
