"""Integrity-checked, bounded lazy loading for champion-only inference."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from collections import OrderedDict
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.config import FEATURE_COLUMNS, PRODUCTION_MODEL_ROOT, PROJECT_ROOT, STOCKS, STOCK_BY_TICKER


class ModelRegistry:
    def __init__(self, pointer_path: Path | None = None, cache_size: int | None = None):
        self.pointer_path = pointer_path or PRODUCTION_MODEL_ROOT / "latest.json"
        configured = cache_size if cache_size is not None else int(os.getenv("MODEL_CACHE_SIZE", "4"))
        self.cache_size = max(1, min(15, configured))
        self._manifest: dict | None = None
        self._manifest_path: Path | None = None
        self._records: dict[str, dict] = {}
        self._comparison: list[dict] | None = None
        self._cache: OrderedDict[str, dict] = OrderedDict()
        self._lock = threading.Lock()

    def _load_manifest(self) -> dict:
        with self._lock:
            if self._manifest is not None:
                return self._manifest
            pointer = json.loads(self.pointer_path.read_text(encoding="utf-8"))
            path = Path(pointer["manifest"])
            self._manifest_path = path if path.is_absolute() else PROJECT_ROOT / path
            manifest = json.loads(self._manifest_path.read_text(encoding="utf-8"))
            records = {record["ticker"]: record for record in manifest["stocks"]}
            if set(records) != set(STOCK_BY_TICKER):
                raise RuntimeError("Production registry does not cover the exact supported watchlist")
            self._records = records
            self._manifest = manifest
            return manifest

    @property
    def manifest(self) -> dict:
        return self._load_manifest()

    @property
    def manifest_path(self) -> Path:
        self._load_manifest()
        assert self._manifest_path is not None
        return self._manifest_path

    def stock_summaries(self) -> list[dict]:
        manifest = self._load_manifest()
        summaries = []
        for stock in STOCKS:
            record = self._records[stock.ticker]
            summaries.append(
                {
                    "slug": stock.slug,
                    "ticker": stock.ticker,
                    "company": stock.name,
                    "sector": stock.sector,
                    "currency": "INR",
                    "champion_family": record["family"],
                    "champion_label": record["model_label"],
                    "baseline_outperformed_models": record["baseline_outperformed_models"],
                }
            )
        return summaries

    def record(self, ticker: str) -> dict:
        self._load_manifest()
        return self._records[ticker]

    def comparison(self, ticker: str) -> list[dict]:
        self._load_manifest()
        manifest_path = self.manifest_path
        with self._lock:
            if self._comparison is None:
                path = manifest_path.parent / "model_comparison.json"
                self._comparison = json.loads(path.read_text(encoding="utf-8"))
        rows = [row for row in self._comparison if row["ticker"] == ticker]
        if len(rows) != 6:
            raise RuntimeError(f"Expected six model evaluations for {ticker}, found {len(rows)}")
        return rows

    def load_package(self, ticker: str) -> dict:
        record = self.record(ticker)
        manifest_path = self.manifest_path
        with self._lock:
            if ticker in self._cache:
                self._cache.move_to_end(ticker)
                return self._cache[ticker]
            path = manifest_path.parent / record["file"]
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            if checksum != record["sha256"]:
                raise RuntimeError(f"Model checksum mismatch for {ticker}")
            package = joblib.load(path)
            if package["ticker"] != ticker or tuple(package["feature_columns"]) != FEATURE_COLUMNS:
                raise RuntimeError(f"Model package validation failed for {ticker}")
            self._cache[ticker] = package
            self._cache.move_to_end(ticker)
            while len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
            return self._cache[ticker]

    def predict(self, ticker: str, row: pd.DataFrame, latest_close: float) -> dict:
        package = self.load_package(ticker)
        record = self.record(ticker)
        predicted_log = float(package["model"].predict(row.loc[:, list(FEATURE_COLUMNS)])[0])
        if not np.isfinite(predicted_log):
            raise RuntimeError(f"Model returned a non-finite prediction for {ticker}")
        interval = record["interval"]
        return {
            "predicted_log_return": predicted_log,
            "predicted_close": latest_close * float(np.exp(predicted_log)),
            "lower": latest_close * float(np.exp(predicted_log + interval["residual_log_lower"])),
            "upper": latest_close * float(np.exp(predicted_log + interval["residual_log_upper"])),
        }

    def health(self) -> dict:
        manifest = self._load_manifest()
        with self._lock:
            loaded = len(self._cache)
        return {
            "status": "ok",
            "experiment_id": manifest["experiment_id"],
            "snapshot_id": manifest["snapshot_id"],
            "models_available": len(manifest["stocks"]),
            "models_loaded": loaded,
            "total_artifact_bytes": manifest["total_artifact_bytes"],
        }
