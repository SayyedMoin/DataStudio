from pathlib import Path

from studio.config import connect

root = Path(__file__).resolve().parent
target = root / "data/gold/output.parquet"
target.parent.mkdir(parents=True, exist_ok=True)
with connect(root) as db:
    # Replace this projection with your transformations.
    table = db.sql("select * from dataset")
    tmp = target.with_suffix(".pending")
    table.write_parquet(str(tmp))
    tmp.replace(target)
print("Published", target)
