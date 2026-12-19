"""Small ML exercise. Train on complete days, hold out the final seven calendar days."""

import os

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"


def evaluate(root=None):
    from sklearn.linear_model import Ridge
    from sklearn.metrics import mean_absolute_error

    from examples.energy.config import ROOT, connect

    with connect(root or ROOT) as db:
        df = db.execute("""
            WITH totals AS (
            SELECT meter_id, day_utc, observed_kwh kwh,
                   lag(observed_kwh,1) OVER w prior_day, lag(observed_kwh,7) OVER w prior_week,
                   lag(missing_slots,1) OVER w miss1, lag(missing_slots,7) OVER w miss7,
                   missing_slots
            FROM daily WINDOW w AS (PARTITION BY meter_id ORDER BY day_utc))
            SELECT * FROM totals
            WHERE missing_slots=0 AND miss1=0 AND miss7=0 ORDER BY day_utc,meter_id
        """).df()
    dates = sorted(df.day_utc.unique())
    if len(dates) < 8:
        raise ValueError("Use the 30-day default demo to get enough complete history.")
    train = df[df.day_utc < dates[-7]]
    test = df[df.day_utc >= dates[-7]]
    features = ["prior_day", "prior_week"]
    model = Ridge().fit(train[features], train.kwh)
    return {
        "task": "Rolling one-day forecasts with known past readings",
        "train_through": str(train.day_utc.max().date()),
        "test_from": str(test.day_utc.min().date()),
        "test_meter_days": len(test),
        "weekly_baseline_mae_kwh": round(mean_absolute_error(test.kwh, test.prior_week), 4),
        "ridge_mae_kwh": round(mean_absolute_error(test.kwh, model.predict(test[features])), 4),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(evaluate(), indent=2))
