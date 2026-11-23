"""Run the complete 15-stock experiment and atomically publish its registry."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from .config import (
    CV_SPLITS,
    EXPERIMENT_ROOT,
    FEATURE_COLUMNS,
    MAX_SEARCH_CANDIDATES,
    PRODUCTION_MODEL_ROOT,
    PROJECT_ROOT,
    REPORT_METRICS_ROOT,
    STOCKS,
)
from .data import load_snapshot
from .features import latest_completed_features
from .modeling import MODEL_FAMILIES, train_stock


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def _model_comparison(model_rows: list[dict]) -> list[dict]:
    fields = (
        "cv_rmse", "cv_mae", "cv_mape_percent", "cv_r2",
        "cv_directional_accuracy_percent", "test_rmse", "test_mae",
        "test_mape_percent", "test_r2", "test_directional_accuracy_percent",
    )
    comparison = []
    for row in model_rows:
        item = {
            "ticker": row["ticker"],
            "family": row["family"],
            "model_label": row["model_label"],
            "selected_champion": bool(row["selected_champion"]),
            "best_parameters": json.loads(row["best_parameters_json"]),
            "candidates_evaluated": int(row["candidates_evaluated"]),
            "cv_observations": int(row["cv_observations"]),
            "interval_test_coverage": (
                float(row["interval_test_coverage"]) if row["selected_champion"] else None
            ),
        }
        item.update({field: float(row[field]) for field in fields})
        comparison.append(item)
    return comparison


def _publish_production_registry(
    experiment_id: str,
    snapshot_manifest: dict,
    summaries: list[dict],
    model_rows: list[dict],
) -> Path:
    final_dir = PRODUCTION_MODEL_ROOT / experiment_id
    staging_dir = PRODUCTION_MODEL_ROOT / f".{experiment_id}.tmp"
    if final_dir.exists() or staging_dir.exists():
        raise FileExistsError(f"Production experiment directory already exists: {experiment_id}")
    staging_dir.mkdir(parents=True)
    histories, _ = load_snapshot()

    try:
        records = []
        for summary in summaries:
            source = Path(summary["champion_model_path"])
            destination = staging_dir / f"{summary['slug']}.joblib"
            shutil.copyfile(source, destination)
            package = joblib.load(destination)
            if package["ticker"] != summary["ticker"]:
                raise ValueError(f"Artifact ticker mismatch for {summary['ticker']}")
            if tuple(package["feature_columns"]) != FEATURE_COLUMNS:
                raise ValueError(f"Artifact feature mismatch for {summary['ticker']}")
            _, latest, latest_close = latest_completed_features(histories[summary["ticker"]])
            predicted_log = float(package["model"].predict(latest)[0])
            predicted_price = latest_close * float(np.exp(predicted_log))
            if not np.isfinite(predicted_price) or predicted_price <= 0:
                raise ValueError(f"Artifact smoke prediction failed for {summary['ticker']}")
            champion_metrics = next(
                row
                for row in model_rows
                if row["ticker"] == summary["ticker"] and row["selected_champion"]
            )
            records.append(
                {
                    "slug": summary["slug"],
                    "ticker": summary["ticker"],
                    "company": summary["company"],
                    "sector": summary["sector"],
                    "file": destination.name,
                    "sha256": _sha256(destination),
                    "size_bytes": destination.stat().st_size,
                    "family": summary["champion"],
                    "model_label": summary["champion_label"],
                    "parameters": summary["champion_parameters"],
                    "trained_at": summary["trained_at"],
                    "training_data_through": summary["training_data_through"],
                    "training_rows": summary["training_rows"],
                    "development_rows": summary["development_rows"],
                    "test_rows": summary["test_rows"],
                    "test_feature_start": summary["test_feature_start"],
                    "test_feature_end": summary["test_feature_end"],
                    "interval": {
                        "method": "development OOF empirical log-residual quantiles",
                        "nominal_coverage": summary["interval_nominal_coverage"],
                        "residual_log_lower": summary["interval_residual_log_lower"],
                        "residual_log_upper": summary["interval_residual_log_upper"],
                        "test_coverage": summary["interval_test_coverage"],
                    },
                    "baseline_outperformed_models": summary["baseline_outperformed_models"],
                    "persistence_outperformed_on_test": summary["persistence_outperformed_on_test"],
                    "persistence_cv": summary["persistence_cv"],
                    "persistence_test": summary["persistence_test"],
                    "champion_cv": {
                        key[3:]: value
                        for key, value in champion_metrics.items()
                        if key.startswith("cv_") and isinstance(value, (int, float))
                    },
                    "champion_test": {
                        key[5:]: value
                        for key, value in champion_metrics.items()
                        if key.startswith("test_") and isinstance(value, (int, float))
                    },
                    "latest_frozen_smoke_prediction": predicted_price,
                }
            )

        manifest = {
            "schema_version": 1,
            "experiment_id": experiment_id,
            "snapshot_id": snapshot_manifest["snapshot_id"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "target": "next_observed_session_log_return_converted_to_adjusted_close",
            "currency": "INR",
            "feature_columns": FEATURE_COLUMNS,
            "versions": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "scikit_learn": sklearn.__version__,
                "joblib": joblib.__version__,
            },
            "stocks": records,
            "total_artifact_bytes": sum(record["size_bytes"] for record in records),
        }
        (staging_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        (staging_dir / "model_comparison.json").write_text(
            json.dumps(_model_comparison(model_rows), indent=2), encoding="utf-8"
        )
        os.replace(staging_dir, final_dir)
    except Exception:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    pointer = {
        "experiment_id": experiment_id,
        "manifest": str((final_dir / "manifest.json").relative_to(PROJECT_ROOT)),
    }
    _atomic_json(PRODUCTION_MODEL_ROOT / "latest.json", pointer)
    return final_dir / "manifest.json"


def run_training(jobs: int = 4, *, compute_importance: bool = True) -> dict:
    histories, snapshot_manifest = load_snapshot()
    experiment_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    work_dir = EXPERIMENT_ROOT / experiment_id
    work_dir.mkdir(parents=True, exist_ok=False)
    summaries = []
    model_rows = []
    candidate_rows = []
    test_frames = []
    champion_oof_frames = []
    importance_rows = []

    for stock in STOCKS:
        print(f"\n=== Training {stock.name} ({stock.ticker}) ===", flush=True)
        result = train_stock(
            stock,
            histories[stock.ticker],
            work_dir,
            jobs=jobs,
            compute_importance=compute_importance,
        )
        summaries.append(result["summary"])
        model_rows.extend(result["model_rows"])
        candidate_rows.extend(result["candidate_rows"])
        test_frames.extend(result["test_predictions"])
        champion_oof_frames.extend(
            frame[frame["selected_champion"]] for frame in result["oof_predictions"]
        )
        importance_rows.extend(result["summary"]["feature_importance"])
        _atomic_json(
            work_dir / "checkpoints" / f"{stock.slug}.json",
            {"summary": result["summary"], "model_rows": result["model_rows"]},
        )

    if len(model_rows) != len(STOCKS) * len(MODEL_FAMILIES):
        raise RuntimeError(f"Expected 90 evaluated models, observed {len(model_rows)}")
    if len(summaries) != len(STOCKS):
        raise RuntimeError("Not every stock has a production champion")

    registry_manifest = _publish_production_registry(
        experiment_id, snapshot_manifest, summaries, model_rows
    )
    metrics_dir = REPORT_METRICS_ROOT / experiment_id
    metrics_dir.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(model_rows).to_csv(metrics_dir / "model_metrics.csv", index=False)
    pd.DataFrame(candidate_rows).to_csv(metrics_dir / "candidate_metrics.csv", index=False)
    pd.concat(test_frames, ignore_index=True).to_csv(metrics_dir / "test_predictions.csv", index=False)
    pd.concat(champion_oof_frames, ignore_index=True).to_csv(
        metrics_dir / "champion_oof_predictions.csv", index=False
    )
    pd.DataFrame(importance_rows).to_csv(metrics_dir / "feature_importance.csv", index=False)

    public_summaries = []
    for summary in summaries:
        cleaned = dict(summary)
        cleaned.pop("champion_model_path", None)
        cleaned.pop("feature_importance", None)
        public_summaries.append(cleaned)
    experiment = {
        "schema_version": 1,
        "experiment_id": experiment_id,
        "snapshot_id": snapshot_manifest["snapshot_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "stocks": len(STOCKS),
        "model_families": MODEL_FAMILIES,
        "evaluated_stock_model_combinations": len(model_rows),
        "tuned_candidates": len(candidate_rows),
        "max_candidates_per_family": MAX_SEARCH_CANDIDATES,
        "time_series_splits": CV_SPLITS,
        "development_fraction": 0.80,
        "production_registry": str(registry_manifest.relative_to(PROJECT_ROOT)),
        "all_fitted_models_local_archive": str(work_dir.relative_to(PROJECT_ROOT)),
        "stock_summaries": public_summaries,
    }
    _atomic_json(metrics_dir / "experiment.json", experiment)
    _atomic_json(
        REPORT_METRICS_ROOT / "latest.json",
        {
            "experiment_id": experiment_id,
            "manifest": str((metrics_dir / "experiment.json").relative_to(PROJECT_ROOT)),
        },
    )
    print(f"\nPublished {len(model_rows)} evaluations and 15 champions: {registry_manifest}")
    print(f"Metrics: {metrics_dir}")
    return experiment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4, help="Parallel candidate workers per stock")
    parser.add_argument("--skip-importance", action="store_true", help="Skip permutation importance for a smoke run")
    arguments = parser.parse_args()
    if arguments.jobs < 1 or arguments.jobs > 8:
        parser.error("--jobs must be between 1 and 8")
    run_training(arguments.jobs, compute_importance=not arguments.skip_importance)
