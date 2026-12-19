"""Independently reconcile the published outputs. Never rebuild data during an audit."""

import json
import sys
from pathlib import Path

import duckdb

from examples.energy.config import ROOT, connect
from examples.energy.pipeline import KEY, require, same_rows
from examples.energy.publish import ensure_idle


def check(root=ROOT):
    root = Path(root)
    data = root / "data"
    ensure_idle(root)
    report = json.loads((data / "run.json").read_text(encoding="utf-8"))
    with connect(root) as db:

        def count(sql):
            return db.execute("SELECT count(*) FROM " + sql).fetchone()[0]

        for name in ("base", "corrections", "meters", "billing"):
            db.read_parquet(str(data / "bronze" / f"{name}.parquet")).create_view("src_" + name)
        require(
            report["identical_after_replay"] is True and report["replay_changes"] == 0,
            "Run log reports replay drift",
        )
        require(
            count("src_base") == report["base_rows"]
            and count("src_corrections") == report["corrections_applied"] > 0
            and count("readings WHERE revision=2") == report["corrections_applied"],
            "Bronze or correction count mismatch",
        )
        require(
            count("readings")
            == report["silver_rows"]
            == report["base_rows"] - report["duplicates_removed"],
            "Silver count mismatch",
        )
        db.execute(
            "CREATE VIEW events AS SELECT * FROM src_base UNION ALL SELECT * FROM src_corrections"
        )
        require(
            not count(f"""(SELECT {KEY}, revision FROM events GROUP BY ALL
                         HAVING min(wh) <> max(wh) OR count(wh) <> count(*))"""),
            "Ambiguous revision",
        )
        db.execute(f"""CREATE VIEW winners AS SELECT * FROM events
                     QUALIFY row_number() OVER (PARTITION BY {KEY} ORDER BY revision DESC) = 1""")
        require(
            same_rows(db, "winners", "readings"), "Silver differs from the latest bronze revisions"
        )
        require(
            not count("readings WHERE slot NOT BETWEEN 0 AND 47 OR wh<0 OR slot IS NULL"),
            "Invalid interval or negative Wh",
        )
        require(
            same_rows(db, "src_meters", "meters")
            and count("meters")
            == count("(SELECT DISTINCT meter_id FROM meters)")
            == report["meters"],
            "Meter dimension mismatch",
        )
        size = report["meters"] * report["days"]
        require(
            count("daily") == count("src_billing") == report["gold_rows"] == size
            and count("(SELECT DISTINCT meter_id, day_utc FROM daily)") == size,
            "Gold grain mismatch",
        )
        db.execute("""CREATE VIEW actuals AS SELECT meter_id, day_utc,
            48-count(*) missing, sum(wh)::BIGINT actual_wh FROM readings GROUP BY ALL""")
        require(count("actuals") == size, "Missing observation groups")
        db.execute("""CREATE VIEW audited AS
             WITH pairs AS (
               SELECT *, CASE WHEN missing=0 THEN actual_wh-billed_wh END gap
               FROM actuals JOIN src_billing USING (meter_id,day_utc) JOIN meters USING(meter_id)
             )
             SELECT meter_id, day_utc, missing, actual_wh/1000.0, billed_wh/1000.0,
                    gap/1000.0, round(abs(gap)*pence_per_kwh/100000.0,2),
                    CASE WHEN missing>0 THEN 'Recover readings'
                         WHEN abs(gap)>=5000 THEN 'Check billing' ELSE 'OK' END
             FROM pairs""")
        require(
            same_rows(db, "daily", "audited"),
            "Gold totals, exceptions or prices disagree with source",
        )
        statuses = dict(db.execute("SELECT status,count(*) FROM daily GROUP BY 1").fetchall())
        amount = db.execute("""SELECT coalesce(round(sum(abs_gap_gbp),2),0) FROM daily
                            WHERE status='Check billing'""").fetchone()[0]
        require(
            statuses == report["status_counts"] and amount == report["review_gbp"],
            "Run log disagrees with gold",
        )
    ensure_idle(root)
    return f"PASS  Data Quality | {report['silver_rows']:,} intervals | {size:,} meter-days | GBP {amount:,.2f} for review"


if __name__ == "__main__":
    try:
        print(check())
    except (KeyError, OSError, ValueError, RuntimeError, duckdb.Error) as exc:
        print(
            f"FAIL  Data Quality | {exc} | Inspect the files or run ds.cmd --project @energy build.",
            file=sys.stderr,
        )
        sys.exit(1)
