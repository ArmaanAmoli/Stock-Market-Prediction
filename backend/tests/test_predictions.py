import asyncio

import pytest
from fastapi import HTTPException

from api.predictions import PredictionService
from api.registry import ModelRegistry
from ml.data import load_snapshot


def test_prediction_cache_and_stale_fallback():
    histories, _ = load_snapshot()
    raw = histories["HDFCBANK.NS"]
    calls = 0

    async def intermittent(_ticker):
        nonlocal calls
        calls += 1
        if calls > 1:
            raise RuntimeError("simulated provider outage")
        return raw

    async def scenario():
        service = PredictionService(
            ModelRegistry(), cache_seconds=0, history_fetcher=intermittent
        )
        first = await service.get_prediction("HDFCBANK.NS")
        second = await service.get_prediction("HDFCBANK.NS")
        return first, second

    first, second = asyncio.run(scenario())
    assert first["ticker"] == "HDFCBANK.NS"
    assert first["prediction_interval"]["lower"] < first["prediction_interval"]["upper"]
    assert second["stale"] is True
    assert second["data_status"] == "stale"
    assert any("provider refresh failed" in warning for warning in second["warnings"])
    assert calls == 2


def test_prediction_returns_cached_response_without_second_fetch():
    histories, _ = load_snapshot()
    calls = 0

    async def available(_ticker):
        nonlocal calls
        calls += 1
        return histories["TCS.NS"]

    async def scenario():
        service = PredictionService(
            ModelRegistry(), cache_seconds=900, history_fetcher=available
        )
        first = await service.get_prediction("TCS.NS")
        second = await service.get_prediction("TCS.NS")
        return first, second

    first, second = asyncio.run(scenario())
    assert calls == 1
    assert first["data_status"] in {"fresh", "stale"}
    assert second["data_status"] in {"cached", "stale"}
    assert second["generated_at"] == first["generated_at"]


def test_trailing_incomplete_provider_bar_is_dropped_with_warning():
    histories, _ = load_snapshot()
    raw = histories["HDFCBANK.NS"].copy()
    raw.iloc[-1, raw.columns.get_loc("Close")] = float("nan")

    async def available(_ticker):
        return raw

    async def scenario():
        service = PredictionService(ModelRegistry(), history_fetcher=available)
        return await service.get_prediction("HDFCBANK.NS")

    payload = asyncio.run(scenario())
    assert payload["market_data_through"] == histories["HDFCBANK.NS"].index[-2].date().isoformat()
    assert any("incomplete OHLCV" in warning for warning in payload["warnings"])


def test_provider_outage_without_cache_is_explicit_503():
    async def unavailable(_ticker):
        raise RuntimeError("simulated provider outage")

    async def scenario():
        service = PredictionService(ModelRegistry(), history_fetcher=unavailable)
        await service.get_prediction("INFY.NS")

    with pytest.raises(HTTPException) as error:
        asyncio.run(scenario())
    assert error.value.status_code == 503
