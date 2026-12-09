"""Export a reproducible training snapshot and its synthetic historical observations."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from ml.pipeline import FEATURES, generate


def export(target):
    target.mkdir(parents=True, exist_ok=True)
    snapshots = generate()
    snapshots.to_csv(target / "training_snapshots.csv", index=False)
    rng = np.random.default_rng(73)
    history = []
    for row in snapshots.itertuples(index=False):
        prediction = pd.Timestamp("2025-01-01") + pd.DateOffset(months=row.month)
        for kind in ("usage", "purchases", "failures", "tickets", "escalations"):
            weeks = rng.multinomial(int(getattr(row, kind)), [.22, .24, .27, .27])
            for week, count in enumerate(weeks, 1):
                history.append((row.account, prediction - pd.Timedelta(days=7 * week), kind, count))
        history.append((row.account, prediction - pd.Timedelta(days=row.recency + 1), "login", 1))
    pd.DataFrame(history, columns=["account", "observed", "kind", "count"]).to_csv(
        target / "historical_observations.csv", index=False
    )
    print(snapshots[FEATURES].describe().round(3).to_string())
    print("Missing fractions", snapshots[FEATURES].isna().mean().round(3).to_dict())
    print("Positive fraction by month", snapshots.groupby("month").churn.mean().round(3).to_dict())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    export(parser.parse_args().output)
