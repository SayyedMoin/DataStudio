from pathlib import Path

from studio.config import connect


def test_source():
    with connect(Path(__file__).resolve().parents[1]) as db:
        assert db.execute("select count(*) from dataset").fetchall()[0][0] > 0
