import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.config import FEATURE_COLUMNS, PROJECT_ROOT, STOCKS
from ml.data import load_snapshot
from ml.features import latest_completed_features


def _read_pointer(path: Path) -> tuple[Path, dict]:
    pointer = json.loads(path.read_text(encoding="utf-8"))
    manifest_path = PROJECT_ROOT / pointer["manifest"]
    return manifest_path, json.loads(manifest_path.read_text(encoding="utf-8"))


def test_production_registry_has_15_valid_compact_champions():
    _, manifest = _read_pointer(PROJECT_ROOT / "backend" / "models" / "latest.json")
    histories, _ = load_snapshot()
    assert len(manifest["stocks"]) == 15
    assert manifest["total_artifact_bytes"] < 50 * 1024 * 1024

    manifest_path = PROJECT_ROOT / json.loads(
        (PROJECT_ROOT / "backend" / "models" / "latest.json").read_text()
    )["manifest"]
    for record in manifest["stocks"]:
        artifact = manifest_path.parent / record["file"]
        assert hashlib.sha256(artifact.read_bytes()).hexdigest() == record["sha256"]
        package = joblib.load(artifact)
        assert package["ticker"] == record["ticker"]
        assert package["family"] == record["family"]
        assert tuple(package["feature_columns"]) == FEATURE_COLUMNS
        _, row, close = latest_completed_features(histories[record["ticker"]])
        predicted = close * np.exp(float(package["model"].predict(row)[0]))
        assert np.isfinite(predicted) and predicted > 0


def test_experiment_contains_all_90_models_and_only_cv_selected_champions():
    experiment_path, experiment = _read_pointer(PROJECT_ROOT / "reports" / "metrics" / "latest.json")
    metrics = pd.read_csv(experiment_path.parent / "model_metrics.csv")
    candidates = pd.read_csv(experiment_path.parent / "candidate_metrics.csv")

    assert experiment["evaluated_stock_model_combinations"] == 90
    assert len(metrics) == 90
    assert len(candidates) == 825
    assert set(metrics["ticker"]) == {stock.ticker for stock in STOCKS}
    assert (metrics.groupby("ticker")["selected_champion"].sum() == 1).all()
    assert (metrics.groupby("ticker")["family"].nunique() == 6).all()
    assert (candidates.groupby(["ticker", "family"]).size() <= 12).all()
    assert metrics["selected_champion"].sum() == 15
