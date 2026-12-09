"""Reproducible monthly snapshots; training features precede the outcome window."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["usage", "recency", "onboarding", "purchases", "subscription", "failures",
            "tickets", "escalations", "csat", "trend"]
ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "data/churn.joblib"


def generate(seed=42, size=12000):
    rng = np.random.default_rng(seed)
    engagement = rng.beta(2.5, 2.3, size)
    subscription = rng.binomial(1, .72, size)
    data = pd.DataFrame({
        "account": np.arange(size),
        "month": np.arange(size) * 12 // size,
        "usage": rng.poisson(2 + 24 * engagement),
        "recency": rng.poisson(2 + 24 * (1 - engagement)),
        "onboarding": np.clip(engagement + rng.normal(.18, .18, size), 0, 1),
        "purchases": rng.poisson(.3 + engagement * (4 - 2 * subscription)),
        "subscription": subscription,
        "failures": rng.poisson(.15 + .65 * (1 - engagement)),
        "tickets": rng.poisson(.3 + 4 * (1 - engagement)),
        "escalations": rng.binomial(2, .05 + .3 * (1 - engagement)),
        "csat": np.clip(2 + 3 * engagement + rng.normal(0, .7, size), 1, 5),
        "trend": np.clip(rng.normal(engagement - .52, .29, size), -1, 1),
    })
    log_odds = (-1.9 - .075 * data.usage + .045 * data.recency - .65 * data.onboarding
                + .48 * data.failures + .55 * data.escalations - .9 * data.trend
                + .6 * (data.usage < 7) * (data.escalations > 0)
                - .22 * data.purchases + .04 * data.month)
    data["churn"] = rng.binomial(1, 1 / (1 + np.exp(-log_odds)))
    data.loc[rng.random(size) < .14, "csat"] = np.nan
    return data


def score(model, frame):
    y = frame.churn
    p = model.predict_proba(frame[FEATURES])[:, 1]
    predicted = p >= .30
    return {
        "precision": precision_score(y, predicted, zero_division=0),
        "recall": recall_score(y, predicted, zero_division=0),
        "f1": f1_score(y, predicted, zero_division=0),
        "roc_auc": roc_auc_score(y, p),
        "pr_auc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "confusion_matrix": confusion_matrix(y, predicted).tolist(),
    }


def train(artifact=MODEL, report_path=ROOT / "data/evaluation.json"):
    data = generate()
    train_set = data[data.month < 7]
    calibration = data[data.month == 7]
    validation = data[data.month.isin([8, 9])]
    test = data[data.month >= 10]
    candidates = {
        "logistic": make_pipeline(SimpleImputer(), StandardScaler(),
                                  LogisticRegression(class_weight="balanced", random_state=42)),
        "forest": make_pipeline(SimpleImputer(), RandomForestClassifier(
            n_estimators=160, max_depth=7, min_samples_leaf=18,
            class_weight="balanced_subsample", random_state=42, n_jobs=2)),
    }
    evaluated = {}
    for name, model in candidates.items():
        model.fit(train_set[FEATURES], train_set.churn)
        calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
        calibrated.fit(calibration[FEATURES], calibration.churn)
        evaluated[name] = (calibrated, score(calibrated, validation))
    winner = max(evaluated, key=lambda name: evaluated[name][1]["pr_auc"])
    model = evaluated[winner][0]
    importance = permutation_importance(model, test[FEATURES], test.churn,
                                        scoring="average_precision", n_repeats=5, random_state=42)
    report = {
        "seed": 42, "accounts": len(data), "selected": winner, "threshold": .30,
        "splits": {name: {"rows": len(frame), "positive_rate": float(frame.churn.mean())}
                   for name, frame in [("train", train_set), ("calibration", calibration),
                                       ("validation", validation), ("test", test)]},
        "missing_csat_rate": float(data.csat.isna().mean()),
        "validation": {name: value[1] for name, value in evaluated.items()},
        "test": score(model, test),
        "permutation_importance": dict(zip(FEATURES, importance.importances_mean.tolist())),
    }
    joblib.dump({"model": model, "reference": train_set[FEATURES].median().to_dict()}, artifact)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=ROOT / "data/evaluation.json")
    args = parser.parse_args()
    print(json.dumps(train(report_path=args.report), indent=2))
