import joblib
import numpy as np

from ml.config import FEATURE_COLUMNS, STOCKS
from ml.features import latest_completed_features
from ml.modeling import (
    MODEL_FAMILIES,
    build_model,
    candidate_parameters,
    regression_metrics,
    train_stock,
)


def test_candidate_grids_are_deterministic_and_bounded():
    for family in MODEL_FAMILIES:
        first = candidate_parameters(family)
        assert first == candidate_parameters(family)
        assert 1 <= len(first) <= 12
        build_model(family, first[0])


def test_price_metrics_include_naive_direction():
    actual = np.array([101.0, 99.0, 103.0])
    base = np.array([100.0, 100.0, 100.0])
    predicted = np.array([102.0, 98.0, 101.0])
    metrics = regression_metrics(actual, predicted, base)
    assert metrics["mae"] == 4 / 3
    assert metrics["directional_accuracy_percent"] == 100


def test_two_family_training_pipeline_serializes_loadable_models(
    synthetic_history_factory, tmp_path
):
    raw = synthetic_history_factory(1000)
    result = train_stock(
        STOCKS[0],
        raw,
        tmp_path,
        families=("linear_regression", "ridge"),
        compute_importance=False,
    )
    assert len(result["model_rows"]) == 2
    assert result["summary"]["champion"] in {"linear_regression", "ridge"}
    assert result["summary"]["development_rows"] == 640
    assert result["summary"]["test_rows"] == 160
    assert result["summary"]["test_feature_start"] > result["summary"]["development_feature_end"]

    package = joblib.load(result["summary"]["champion_model_path"])
    _, row, _ = latest_completed_features(raw)
    prediction = package["model"].predict(row)
    assert np.isfinite(prediction).all()
    assert tuple(package["feature_columns"]) == FEATURE_COLUMNS
    assert package["training_rows"] == 800


def test_rbf_svr_smoke(synthetic_history_factory):
    raw = synthetic_history_factory(550)
    from ml.features import make_training_dataset

    dataset = make_training_dataset(raw)
    model = build_model("svr_rbf", candidate_parameters("svr_rbf")[1])
    model.fit(dataset[list(FEATURE_COLUMNS)], dataset["target_log_return"])
    prediction = model.predict(dataset[list(FEATURE_COLUMNS)].iloc[[-1]])
    assert np.isfinite(prediction[0])
