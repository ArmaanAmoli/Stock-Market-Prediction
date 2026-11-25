"""Asynchronous latest-data inference with explicit cache and stale semantics."""

from __future__ import annotations

import asyncio
import copy
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Awaitable, Callable

import numpy as np
import pandas as pd
from fastapi import HTTPException

from ml.config import STOCK_BY_TICKER
from ml.features import latest_completed_features

from .calendar import completed_daily_bars, expected_next_session, latest_expected_completed_session
from .registry import ModelRegistry

logger = logging.getLogger(__name__)
DISCLAIMER = "Educational research only; not financial advice or a guaranteed forecast."


@dataclass
class CacheEntry:
    payload: dict
    stored_monotonic: float


class PredictionService:
    def __init__(
        self,
        registry: ModelRegistry,
        *,
        cache_seconds: int | None = None,
        history_fetcher: Callable[[str], Awaitable[pd.DataFrame]] | None = None,
    ):
        self.registry = registry
        self.cache_seconds = cache_seconds if cache_seconds is not None else int(
            os.getenv("PREDICTION_CACHE_SECONDS", "900")
        )
        self._history_fetcher = history_fetcher
        self._cache: dict[str, CacheEntry] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    async def _fetch_history(self, ticker: str) -> pd.DataFrame:
        if self._history_fetcher is not None:
            return await self._history_fetcher(ticker)
        from utilities.yahooFinanceDataRetrival import collect_data

        return await collect_data(ticker=ticker, period="3y", interval="1d", auto_adjust=True)

    def _build_prediction(self, ticker: str, history: pd.DataFrame) -> dict:
        completed = completed_daily_bars(history)
        if completed.empty:
            raise ValueError(f"No completed daily bars available for {ticker}")
        required = ["Open", "High", "Low", "Close", "Volume"]
        missing_columns = [column for column in required if column not in completed]
        if missing_columns:
            raise ValueError(f"Provider history is missing columns: {missing_columns}")
        valid_rows = completed[required].notna().all(axis=1).to_numpy()
        if not valid_rows.any():
            raise ValueError(f"No complete OHLCV rows available for {ticker}")
        last_valid = int(np.flatnonzero(valid_rows)[-1])
        if not valid_rows[: last_valid + 1].all():
            raise ValueError("Provider history contains an interior incomplete OHLCV row")
        dropped_sessions = [pd.Timestamp(value).date().isoformat() for value in completed.index[~valid_rows]]
        completed = completed.iloc[: last_valid + 1]
        session, row, latest_close = latest_completed_features(completed)
        result = self.registry.predict(ticker, row, latest_close)
        record = self.registry.record(ticker)
        stock = STOCK_BY_TICKER[ticker]
        expected_latest = latest_expected_completed_session()
        market_stale = session < expected_latest
        target_session = expected_next_session(session)
        predicted_close = float(result["predicted_close"])
        now = datetime.now(timezone.utc).isoformat()
        warnings = [
            "The 90% interval is empirical and heuristic; future coverage is not guaranteed."
        ]
        if record["baseline_outperformed_models"] or record["persistence_outperformed_on_test"]:
            warnings.append(
                "Persistence outperformed this champion in development and/or test evaluation; no reliable predictive advantage has been demonstrated."
            )
        if dropped_sessions:
            warnings.append(
                "Dropped trailing provider rows with incomplete OHLCV values: "
                + ", ".join(dropped_sessions)
            )
        if market_stale:
            warnings.append(
                "The provider's latest completed bar predates the latest expected NSE session; the market data may be delayed or an exceptional closure may not be in the calendar."
            )

        return {
            "ticker": ticker,
            "slug": stock.slug,
            "company": stock.name,
            "sector": stock.sector,
            "currency": "INR",
            "horizon": "next_trading_session",
            "market_data_through": session.date().isoformat(),
            "expected_target_session": target_session.date().isoformat(),
            "latest_completed_close": round(latest_close, 4),
            "predicted_close": round(predicted_close, 4),
            "predicted_change": round(predicted_close - latest_close, 4),
            "predicted_percent_change": round((predicted_close / latest_close - 1) * 100, 4),
            "prediction_interval": {
                "lower": round(float(result["lower"]), 4),
                "upper": round(float(result["upper"]), 4),
                "nominal_coverage": record["interval"]["nominal_coverage"],
                "test_coverage": record["interval"]["test_coverage"],
                "method": "Development out-of-fold empirical log-residual quantiles; not a guaranteed confidence interval",
            },
            "model": {
                "family": record["family"],
                "label": record["model_label"],
                "parameters": record["parameters"],
                "trained_at": record["trained_at"],
                "training_data_through": record["training_data_through"],
                "training_rows": record["training_rows"],
            },
            "evaluation": {
                "cv_rmse": record["champion_cv"]["rmse"],
                "test_rmse": record["champion_test"]["rmse"],
                "test_mae": record["champion_test"]["mae"],
                "test_mape_percent": record["champion_test"]["mape_percent"],
                "test_r2": record["champion_test"]["r2"],
                "test_directional_accuracy_percent": record["champion_test"]["directional_accuracy_percent"],
                "persistence_cv_rmse": record["persistence_cv"]["rmse"],
                "persistence_test_rmse": record["persistence_test"]["rmse"],
                "baseline_outperformed_models": record["baseline_outperformed_models"],
                "persistence_outperformed_on_test": record["persistence_outperformed_on_test"],
            },
            "data_status": "stale" if market_stale else "fresh",
            "stale": market_stale,
            "generated_at": now,
            "served_at": now,
            "cache_age_seconds": 0.0,
            "warnings": warnings,
            "disclaimer": DISCLAIMER,
        }

    @staticmethod
    def _cached_payload(entry: CacheEntry, *, refresh_error: bool = False) -> dict:
        payload = copy.deepcopy(entry.payload)
        age = max(0.0, time.monotonic() - entry.stored_monotonic)
        payload["served_at"] = datetime.now(timezone.utc).isoformat()
        payload["cache_age_seconds"] = round(age, 3)
        payload["data_status"] = "stale" if payload["stale"] or refresh_error else "cached"
        payload["stale"] = bool(payload["stale"] or refresh_error)
        if refresh_error:
            payload["warnings"] = payload["warnings"] + [
                "Live provider refresh failed; this is the last successful cached prediction, not newly refreshed market data."
            ]
        return payload

    async def get_prediction(self, ticker: str) -> dict:
        entry = self._cache.get(ticker)
        if entry and time.monotonic() - entry.stored_monotonic < self.cache_seconds:
            return self._cached_payload(entry)

        lock = self._locks.setdefault(ticker, asyncio.Lock())
        async with lock:
            entry = self._cache.get(ticker)
            if entry and time.monotonic() - entry.stored_monotonic < self.cache_seconds:
                return self._cached_payload(entry)
            try:
                history = await self._fetch_history(ticker)
                payload = await asyncio.to_thread(self._build_prediction, ticker, history)
                self._cache[ticker] = CacheEntry(payload=payload, stored_monotonic=time.monotonic())
                return copy.deepcopy(payload)
            except Exception as error:
                logger.warning("Prediction refresh failed for %s: %s", ticker, type(error).__name__)
                if entry:
                    return self._cached_payload(entry, refresh_error=True)
                raise HTTPException(
                    status_code=503,
                    detail=f"Live market data is unavailable for {ticker} and no cached prediction exists",
                ) from error
