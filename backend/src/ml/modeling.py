"""Classical regressors, chronological tuning, evaluation, and serialization."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import BaseEstimator
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_percentage_error, r2_score, root_mean_squared_error
from sklearn.model_selection import ParameterGrid, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from .config import (
    CV_SPLITS,
    DEVELOPMENT_FRACTION,
    FEATURE_COLUMNS,
    INTERVAL_COVERAGE,
    MAX_SEARCH_CANDIDATES,
    RANDOM_STATE,
    Stock,
)
from .features import make_training_dataset

MODEL_FAMILIES = (
    "linear_regression",
    "ridge",
    "svr_rbf",
    "random_forest",
    "extra_trees",
    "hist_gradient_boosting",
)
MODEL_LABELS = {
    "linear_regression": "Linear Regression",
    "ridge": "Ridge Regression",
    "svr_rbf": "RBF Support Vector Regression",
    "random_forest": "Random Forest",
    "extra_trees": "Extra Trees",
    "hist_gradient_boosting": "Histogram Gradient Boosting",
}


def candidate_parameters(family: str) -> list[dict]:
    if family == "linear_regression":
        return [{}]
    if family == "ridge":
        return [{"alpha": alpha} for alpha in (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)]
    if family == "svr_rbf":
        grid = list(ParameterGrid({"C": [0.1, 1.0, 10.0, 100.0], "epsilon": [0.05, 0.1, 0.2], "gamma": ["scale"]}))
    elif family in {"random_forest", "extra_trees"}:
        grid = list(
            ParameterGrid(
                {
                    "max_depth": [4, 8, None],
                    "min_samples_leaf": [2, 5, 10],
                    "max_features": [0.7, 1.0],
                }
            )
        )
    elif family == "hist_gradient_boosting":
        grid = list(
            ParameterGrid(
                {
                    "learning_rate": [0.03, 0.07, 0.12],
                    "max_leaf_nodes": [7, 15, 31],
                    "l2_regularization": [0.0, 1.0],
                }
            )
        )
    else:
        raise ValueError(f"Unknown model family: {family}")

    if len(grid) <= MAX_SEARCH_CANDIDATES:
        return grid
    offset = MODEL_FAMILIES.index(family)
    rng = np.random.default_rng(RANDOM_STATE + offset)
    indices = rng.choice(len(grid), size=MAX_SEARCH_CANDIDATES, replace=False)
    selected = [grid[int(index)] for index in indices]
    if grid[0] not in selected:
        selected[0] = grid[0]
    return selected


def build_model(family: str, parameters: dict) -> BaseEstimator:
    if family == "linear_regression":
        return Pipeline([("scaler", StandardScaler()), ("regressor", LinearRegression())])
    if family == "ridge":
        return Pipeline([("scaler", StandardScaler()), ("regressor", Ridge(**parameters))])
    if family == "svr_rbf":
        pipeline = Pipeline([("scaler", StandardScaler()), ("regressor", SVR(**parameters))])
        return TransformedTargetRegressor(regressor=pipeline, transformer=StandardScaler())
    if family == "random_forest":
        return RandomForestRegressor(
            n_estimators=200, random_state=RANDOM_STATE, n_jobs=1, **parameters
        )
    if family == "extra_trees":
        return ExtraTreesRegressor(
            n_estimators=200, random_state=RANDOM_STATE, n_jobs=1, **parameters
        )
    if family == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(
            max_iter=180,
            early_stopping=False,
            random_state=RANDOM_STATE,
            **parameters,
        )
    raise ValueError(f"Unknown model family: {family}")


def regression_metrics(actual: np.ndarray, predicted: np.ndarray, base: np.ndarray) -> dict:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    base = np.asarray(base, dtype=float)
    return {
        "rmse": float(root_mean_squared_error(actual, predicted)),
        "mae": float(np.mean(np.abs(actual - predicted))),
        "mape_percent": float(mean_absolute_percentage_error(actual, predicted) * 100),
        "r2": float(r2_score(actual, predicted)),
        "directional_accuracy_percent": float(
            np.mean(np.sign(actual - base) == np.sign(predicted - base)) * 100
        ),
    }


def metrics_from_log_predictions(
    actual: np.ndarray, base: np.ndarray, predicted_log_return: np.ndarray
) -> dict:
    predicted = base * np.exp(predicted_log_return)
    return regression_metrics(actual, predicted, base)


def _evaluate_candidate(
    family: str,
    candidate_index: int,
    parameters: dict,
    X: pd.DataFrame,
    y: np.ndarray,
    base: np.ndarray,
    actual: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
) -> dict:
    oof = np.full(len(X), np.nan, dtype=float)
    fold_rmse = []
    for fold, (train_indices, validation_indices) in enumerate(splits, start=1):
        model = build_model(family, parameters)
        model.fit(X.iloc[train_indices], y[train_indices])
        predicted_log = np.asarray(model.predict(X.iloc[validation_indices]), dtype=float)
        oof[validation_indices] = predicted_log
        predicted_price = base[validation_indices] * np.exp(predicted_log)
        score = root_mean_squared_error(actual[validation_indices], predicted_price)
        fold_rmse.append(float(score))
    return {
        "family": family,
        "candidate_index": candidate_index,
        "parameters": parameters,
        "fold_rmse": fold_rmse,
        "mean_fold_rmse": float(np.mean(fold_rmse)),
        "std_fold_rmse": float(np.std(fold_rmse)),
        "oof": oof,
    }


def _tune_family(
    family: str,
    X: pd.DataFrame,
    y: np.ndarray,
    base: np.ndarray,
    actual: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
    jobs: int,
) -> tuple[dict, list[dict]]:
    candidates = candidate_parameters(family)
    evaluated = Parallel(n_jobs=jobs)(
        delayed(_evaluate_candidate)(family, index, parameters, X, y, base, actual, splits)
        for index, parameters in enumerate(candidates)
    )
    best = min(evaluated, key=lambda item: (item["mean_fold_rmse"], item["std_fold_rmse"], item["candidate_index"]))
    candidate_rows = []
    for item in evaluated:
        candidate_rows.append(
            {
                "family": family,
                "candidate_index": item["candidate_index"],
                "parameters_json": json.dumps(item["parameters"], sort_keys=True),
                "mean_fold_rmse": item["mean_fold_rmse"],
                "std_fold_rmse": item["std_fold_rmse"],
                **{f"fold_{index}_rmse": score for index, score in enumerate(item["fold_rmse"], start=1)},
            }
        )
    return best, candidate_rows


def _feature_importance(
    family: str,
    parameters: dict,
    development: pd.DataFrame,
) -> list[dict]:
    split = int(len(development) * 0.75)
    train = development.iloc[:split]
    validation = development.iloc[split:]
    model = build_model(family, parameters)
    model.fit(train[list(FEATURE_COLUMNS)], train["target_log_return"].to_numpy())
    result = permutation_importance(
        model,
        validation[list(FEATURE_COLUMNS)],
        validation["target_log_return"].to_numpy(),
        scoring="neg_root_mean_squared_error",
        n_repeats=8,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )
    order = np.argsort(result.importances_mean)[::-1]
    return [
        {
            "feature": FEATURE_COLUMNS[index],
            "importance_mean": float(result.importances_mean[index]),
            "importance_std": float(result.importances_std[index]),
        }
        for index in order
    ]


def train_stock(
    stock: Stock,
    raw: pd.DataFrame,
    work_dir: Path,
    *,
    jobs: int = 1,
    families: Iterable[str] = MODEL_FAMILIES,
    compute_importance: bool = True,
) -> dict:
    """Tune and evaluate one stock; test data never influences model selection."""
    families = tuple(families)
    dataset = make_training_dataset(raw)
    development_end = int(len(dataset) * DEVELOPMENT_FRACTION)
    development = dataset.iloc[:development_end]
    test = dataset.iloc[development_end:]
    if len(test) < 100 or len(development) < 500:
        raise ValueError(f"Insufficient chronological development/test rows for {stock.ticker}")

    X = development[list(FEATURE_COLUMNS)]
    y = development["target_log_return"].to_numpy()
    base = development["base_close"].to_numpy()
    actual = development["target_close"].to_numpy()
    splits = list(TimeSeriesSplit(n_splits=CV_SPLITS).split(X))
    trained_at = datetime.now(timezone.utc).isoformat()
    model_dir = work_dir / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    family_results = {}
    candidate_rows = []
    for family in families:
        best, candidates = _tune_family(family, X, y, base, actual, splits, jobs)
        for row in candidates:
            row.update({"ticker": stock.ticker, "slug": stock.slug})
        candidate_rows.extend(candidates)
        family_results[family] = best
        print(f"{stock.ticker} {family}: CV RMSE {best['mean_fold_rmse']:.5f}", flush=True)

    champion = min(family_results, key=lambda family: (family_results[family]["mean_fold_rmse"], MODEL_FAMILIES.index(family)))
    covered = ~np.isnan(family_results[champion]["oof"])
    persistence_cv = np.zeros(len(development), dtype=float)
    average_cv = np.full(len(development), np.nan, dtype=float)
    for train_indices, validation_indices in splits:
        average_cv[validation_indices] = float(np.mean(y[train_indices]))
    persistence_cv_metrics = metrics_from_log_predictions(actual[covered], base[covered], persistence_cv[covered])
    average_cv_metrics = metrics_from_log_predictions(actual[covered], base[covered], average_cv[covered])

    model_rows = []
    test_prediction_frames = []
    oof_frames = []
    final_model_paths = {}
    for family in families:
        best = family_results[family]
        mask = ~np.isnan(best["oof"])
        cv_metrics = metrics_from_log_predictions(actual[mask], base[mask], best["oof"][mask])
        evaluation_model = build_model(family, best["parameters"])
        evaluation_model.fit(X, y)
        test_log = np.asarray(evaluation_model.predict(test[list(FEATURE_COLUMNS)]), dtype=float)
        test_metrics = metrics_from_log_predictions(
            test["target_close"].to_numpy(), test["base_close"].to_numpy(), test_log
        )
        selected = family == champion
        row = {
            "ticker": stock.ticker,
            "slug": stock.slug,
            "company": stock.name,
            "sector": stock.sector,
            "family": family,
            "model_label": MODEL_LABELS[family],
            "selected_champion": selected,
            "best_parameters_json": json.dumps(best["parameters"], sort_keys=True),
            "candidates_evaluated": len(candidate_parameters(family)),
            "cv_observations": int(mask.sum()),
            **{f"cv_{key}": value for key, value in cv_metrics.items()},
            "cv_mean_fold_rmse": best["mean_fold_rmse"],
            "cv_std_fold_rmse": best["std_fold_rmse"],
            **{f"test_{key}": value for key, value in test_metrics.items()},
        }
        model_rows.append(row)
        predicted_price = test["base_close"].to_numpy() * np.exp(test_log)
        test_prediction_frames.append(
            pd.DataFrame(
                {
                    "ticker": stock.ticker,
                    "slug": stock.slug,
                    "family": family,
                    "session": test.index,
                    "target_date": test["target_date"].to_numpy(),
                    "base_close": test["base_close"].to_numpy(),
                    "actual_close": test["target_close"].to_numpy(),
                    "predicted_close": predicted_price,
                    "selected_champion": selected,
                }
            )
        )
        oof_frames.append(
            pd.DataFrame(
                {
                    "ticker": stock.ticker,
                    "slug": stock.slug,
                    "family": family,
                    "session": development.index[mask],
                    "target_date": development["target_date"].to_numpy()[mask],
                    "base_close": base[mask],
                    "actual_close": actual[mask],
                    "predicted_close": base[mask] * np.exp(best["oof"][mask]),
                    "selected_champion": selected,
                }
            )
        )

        final_model = build_model(family, best["parameters"])
        final_model.fit(
            dataset[list(FEATURE_COLUMNS)], dataset["target_log_return"].to_numpy()
        )
        package = {
            "schema_version": 1,
            "ticker": stock.ticker,
            "family": family,
            "parameters": best["parameters"],
            "feature_columns": FEATURE_COLUMNS,
            "model": final_model,
            "trained_at": trained_at,
            "training_data_through": raw.index[-1].date().isoformat(),
            "training_rows": len(dataset),
        }
        model_path = model_dir / f"{stock.slug}__{family}.joblib"
        joblib.dump(package, model_path, compress=3)
        final_model_paths[family] = str(model_path)

    champion_best = family_results[champion]
    champion_mask = ~np.isnan(champion_best["oof"])
    champion_oof_predicted = base[champion_mask] * np.exp(champion_best["oof"][champion_mask])
    log_residuals = np.log(actual[champion_mask] / champion_oof_predicted)
    alpha = (1 - INTERVAL_COVERAGE) / 2
    residual_lower, residual_upper = np.quantile(log_residuals, [alpha, 1 - alpha])
    champion_row = next(row for row in model_rows if row["family"] == champion)
    champion_test_predictions = test_prediction_frames[families.index(champion)]
    test_base = champion_test_predictions["base_close"].to_numpy()
    test_predicted_log = np.log(champion_test_predictions["predicted_close"].to_numpy() / test_base)
    test_lower = test_base * np.exp(test_predicted_log + residual_lower)
    test_upper = test_base * np.exp(test_predicted_log + residual_upper)
    interval_test_coverage = float(
        np.mean(
            (champion_test_predictions["actual_close"].to_numpy() >= test_lower)
            & (champion_test_predictions["actual_close"].to_numpy() <= test_upper)
        )
    )
    champion_row["interval_test_coverage"] = interval_test_coverage

    importance = (
        _feature_importance(champion, champion_best["parameters"], development)
        if compute_importance
        else []
    )
    for row in importance:
        row.update({"ticker": stock.ticker, "slug": stock.slug, "family": champion})

    persistence_test_metrics = metrics_from_log_predictions(
        test["target_close"].to_numpy(), test["base_close"].to_numpy(), np.zeros(len(test))
    )
    average_test_metrics = metrics_from_log_predictions(
        test["target_close"].to_numpy(),
        test["base_close"].to_numpy(),
        np.full(len(test), float(np.mean(y))),
    )
    summary = {
        "ticker": stock.ticker,
        "slug": stock.slug,
        "company": stock.name,
        "sector": stock.sector,
        "champion": champion,
        "champion_label": MODEL_LABELS[champion],
        "champion_parameters": champion_best["parameters"],
        "champion_model_path": final_model_paths[champion],
        "trained_at": trained_at,
        "training_rows": len(dataset),
        "development_rows": len(development),
        "test_rows": len(test),
        "development_feature_start": development.index[0].date().isoformat(),
        "development_feature_end": development.index[-1].date().isoformat(),
        "test_feature_start": test.index[0].date().isoformat(),
        "test_feature_end": test.index[-1].date().isoformat(),
        "training_data_through": raw.index[-1].date().isoformat(),
        "interval_nominal_coverage": INTERVAL_COVERAGE,
        "interval_residual_log_lower": float(residual_lower),
        "interval_residual_log_upper": float(residual_upper),
        "interval_test_coverage": interval_test_coverage,
        "persistence_cv": persistence_cv_metrics,
        "historical_average_cv": average_cv_metrics,
        "persistence_test": persistence_test_metrics,
        "historical_average_test": average_test_metrics,
        "baseline_outperformed_models": bool(
            persistence_cv_metrics["rmse"] < champion_row["cv_rmse"]
        ),
        "persistence_outperformed_on_test": bool(
            persistence_test_metrics["rmse"] < champion_row["test_rmse"]
        ),
        "feature_importance": importance,
    }
    return {
        "summary": summary,
        "model_rows": model_rows,
        "candidate_rows": candidate_rows,
        "test_predictions": test_prediction_frames,
        "oof_predictions": oof_frames,
        "final_model_paths": final_model_paths,
    }
