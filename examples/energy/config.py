from pathlib import Path

from examples.energy.publish import ensure_idle
from studio.config import connect as session

ROOT = Path(__file__).resolve().parent


def connect(root=ROOT, *, views=True):
    ensure_idle(root)
    db = session(root, views=False)
    if views:
        for name, path in {
            "daily": "gold/FactDaily",
            "meters": "gold/DimMeter",
            "readings": "silver/readings",
        }.items():
            file = root / "data" / (path + ".parquet")
            if file.is_file():
                db.read_parquet(str(file)).create_view(name)
    return db
