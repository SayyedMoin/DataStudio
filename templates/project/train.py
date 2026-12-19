from pathlib import Path

from sklearn.ensemble import IsolationForest

from studio.config import connect

root = Path(__file__).resolve().parent
with connect(root) as db:
    frame = db.sql("select * from dataset limit 10000").df()
features = frame.select_dtypes(include="number").dropna(axis=1, how="all")
if features.empty or len(features) < 2:
    raise SystemExit("Provide two or more rows with a numeric feature.")
frame["outlier_score"] = (
    -IsolationForest(random_state=42, n_jobs=1)
    .fit(features.fillna(features.median()))
    .score_samples(features.fillna(features.median()))
)
frame.to_csv(root / "results/scores.csv", index=False)
print("Saved results/scores.csv. Review identifiers before using features.")
