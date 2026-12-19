"""Generate deterministic synthetic telemetry and prove correction replay is a no-op."""

import argparse
import json
import tempfile
from pathlib import Path

from examples.energy.config import ROOT, connect
from examples.energy.publish import ensure_idle, publish

KEY = "meter_id, day_utc, slot"
MERGE = """
MERGE INTO clean AS c USING incoming AS i
ON c.meter_id=i.meter_id AND c.day_utc=i.day_utc AND c.slot=i.slot
WHEN MATCHED AND i.revision>c.revision THEN
    UPDATE SET revision=i.revision, wh=i.wh
WHEN NOT MATCHED THEN INSERT (meter_id,day_utc,slot,revision,wh)
    VALUES (i.meter_id,i.day_utc,i.slot,i.revision,i.wh)
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def same_rows(db, left, right):
    """Compare multisets in both directions, including multiplicity."""
    for a, b in [(left, right), (right, left)]:
        if db.execute(f"SELECT * FROM {a} EXCEPT ALL SELECT * FROM {b} LIMIT 1").fetchone():
            return False
    return True


def apply_batch(db, batch):
    """Reject ambiguous revisions, including conflicts with the current winning row."""
    require(batch in ("base", "corrections"), "Unknown batch")
    conflict = db.execute(f"""
        SELECT 1 FROM {batch} GROUP BY {KEY}, revision HAVING min(wh)<>max(wh)
        UNION ALL
        SELECT 1 FROM {batch} b JOIN clean c USING ({KEY},revision)
        WHERE b.wh<>c.wh LIMIT 1
    """).fetchone()
    require(not conflict, "Conflicting payloads for the same key and revision")
    db.execute(f"""
        CREATE OR REPLACE TEMP VIEW incoming AS
        SELECT * FROM {batch}
        QUALIFY row_number() OVER (PARTITION BY {KEY} ORDER BY revision DESC)=1
    """)
    return db.execute(MERGE).fetchone()[0]


def export(db, query, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    safe = path.as_posix().replace("'", "''")
    db.execute(f"COPY ({query}) TO '{safe}' (FORMAT PARQUET, COMPRESSION ZSTD)")


def generate(db, stage, meters, days):
    # Integer Wh makes equality checks exact. January UTC avoids DST transitions.
    db.execute(f"""
        CREATE TABLE meter_source AS
        SELECT i::INTEGER meter_id,
            CASE i%3 WHEN 0 THEN 'Office' WHEN 1 THEN 'Shop' ELSE 'Workshop' END segment,
            (20+i%7)::INTEGER pence_per_kwh
        FROM range(1,{meters + 1}) t(i)
    """)
    db.execute(f"""
        CREATE VIEW truth AS
        SELECT meter_id, d::INTEGER n, DATE '2026-01-01' + d::INTEGER day_utc,
            s::INTEGER slot, (500+(meter_id*17+d*13+s*7)%400+
            CASE WHEN s BETWEEN 16 AND 35 THEN 800 ELSE 0 END)::INTEGER wh,
            (meter_id+d)%47=0 AND s=11 AS missing,
            (meter_id+d-1)%31=0 AND s=22 AS late,
            (meter_id+d-1)%7=0 AND s=7 AS duplicate
        FROM meter_source CROSS JOIN range({days}) dates(d) CROSS JOIN range(48) slots(s)
    """)
    bronze = stage / "bronze"
    export(db, "SELECT * FROM meter_source ORDER BY 1", bronze / "meters.parquet")
    export(
        db,
        f"""
        SELECT {KEY}, 1 AS revision, wh+IF(late,250,0) AS wh FROM truth WHERE NOT missing
        UNION ALL SELECT {KEY},1,wh FROM truth WHERE duplicate ORDER BY 1,2,3
    """,
        bronze / "base.parquet",
    )
    export(
        db,
        f"SELECT {KEY},2 AS revision,wh FROM truth WHERE late ORDER BY 1,2,3",
        bronze / "corrections.parquet",
    )
    export(
        db,
        """
        SELECT meter_id, day_utc, sum(wh)::BIGINT-IF((meter_id+n)%23=0,6000,0) AS billed_wh
        FROM truth GROUP BY meter_id, day_utc, n ORDER BY 1,2
    """,
        bronze / "billing.parquet",
    )
    for name in ("meters", "billing", "base", "corrections"):
        db.read_parquet(str(bronze / f"{name}.parquet")).create_view(name)


def transform(db, stage, meters, days):
    def scalar(query):
        return db.execute(query).fetchone()[0]

    db.execute("CREATE TABLE clean AS SELECT * FROM base LIMIT 0")
    initial = apply_batch(db, "base")
    changed = apply_batch(db, "corrections")
    require(
        changed > 0 and changed == scalar("SELECT count(*) FROM corrections"),
        "Expected the first late batch to change every corrected slot",
    )
    # Snapshot the winning rows before replay. Compare to the result after replay, not a checksum.
    silver = stage / "silver" / "readings.parquet"
    export(db, f"SELECT * FROM clean ORDER BY {KEY}", silver)
    db.read_parquet(str(silver)).create_view("before_replay")
    replay = apply_batch(db, "corrections")
    require(replay == 0 and same_rows(db, "before_replay", "clean"), "Replay changed silver")
    db.execute(f"""CREATE VIEW expected AS SELECT {KEY}, IF(late,2,1) revision, wh
                   FROM truth WHERE NOT missing""")
    require(same_rows(db, "expected", "clean"), "Silver disagrees with the synthetic truth")
    require(
        scalar(f"SELECT count(*) FROM (SELECT {KEY} FROM clean GROUP BY ALL HAVING count(*)>1)")
        == 0,
        "Duplicate slot in silver",
    )
    db.execute("""
        CREATE TABLE daily AS WITH observed AS (
            SELECT meter_id, day_utc, count(*) slots, sum(wh)::BIGINT observed_wh
            FROM clean GROUP BY 1,2
        ), paired AS (
            SELECT meter_id, day_utc, (48-coalesce(slots,0))::INTEGER AS missing_slots,
              observed_wh, billed_wh, pence_per_kwh,
              IF(slots=48,observed_wh-billed_wh,NULL) AS delta_wh
            FROM billing LEFT JOIN observed USING(meter_id,day_utc) JOIN meters USING(meter_id)
        )
        SELECT meter_id, day_utc, missing_slots, observed_wh/1000.0 observed_kwh,
               billed_wh/1000.0 billed_kwh, delta_wh/1000.0 signed_gap_kwh,
               round(abs(delta_wh)*pence_per_kwh/100000.0,2) abs_gap_gbp,
               CASE WHEN missing_slots>0 THEN 'Recover readings'
                    WHEN abs(delta_wh)>=5000 THEN 'Check billing' ELSE 'OK' END status
        FROM paired
    """)
    require(
        scalar("SELECT count(*) FROM daily") == meters * days
        and scalar("SELECT count(DISTINCT (meter_id,day_utc)) FROM daily") == meters * days,
        "Missing or duplicate meter-days",
    )
    require(
        scalar("SELECT sum(missing_slots) FROM daily") == meters * days * 48 - initial,
        "Failed interval reconciliation",
    )
    require(
        scalar("""SELECT count(*) FROM daily WHERE
            (missing_slots>0 AND (abs_gap_gbp IS NOT NULL OR status<>'Recover readings')) OR
            (missing_slots=0 AND signed_gap_kwh IS DISTINCT FROM
              IF((meter_id+(day_utc-DATE '2026-01-01'))%23=0,6.0,0.0))""")
        == 0,
        "Billing reconciliation failed",
    )
    export(db, "SELECT * FROM meters ORDER BY 1", stage / "gold/DimMeter.parquet")
    export(db, "SELECT * FROM daily ORDER BY 2,1", stage / "gold/FactDaily.parquet")
    nbase = scalar("SELECT count(*) FROM base")
    return dict(
        meters=meters,
        days=days,
        base_rows=nbase,
        duplicates_removed=nbase - initial,
        corrections_applied=changed,
        replay_changes=replay,
        identical_after_replay=True,
        silver_rows=initial,
        gold_rows=meters * days,
        status_counts=dict(db.execute("SELECT status,count(*) FROM daily GROUP BY 1").fetchall()),
        review_gbp=scalar(
            "SELECT coalesce(round(sum(abs_gap_gbp),2),0) FROM daily WHERE status='Check billing'"
        ),
    )


def build(meters=1000, days=30, root=ROOT):
    require(
        type(meters) is int and meters > 0 and type(days) is int and 1 <= days <= 31,
        "Use positive meters and 1 to 31 January days",
    )
    ensure_idle(root)
    data = Path(root) / "data"
    data.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data, prefix=".stage-") as target:
        stage = Path(target)
        with connect(root, views=False) as db:
            generate(db, stage, meters, days)
            report = transform(db, stage, meters, days)
        (stage / "run.json").write_text(
            json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        publish(stage, data)
    return report


def main():
    cli = argparse.ArgumentParser(description="Rebuild the synthetic January data")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--scale", type=int, default=1, help="Multiplier of 1,000 meters")
    group.add_argument("--meters", type=int)
    cli.add_argument("--days", type=int, default=30)
    args = cli.parse_args()
    meters = args.meters if args.meters is not None else 1000 * args.scale
    try:
        print(json.dumps(build(meters, args.days), sort_keys=True, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
