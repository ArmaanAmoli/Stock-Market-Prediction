from fastapi.testclient import TestClient

import server
from api.predictions import PredictionService
from ml.data import load_snapshot


def test_catalog_models_health_and_pruned_surface():
    with TestClient(server.app) as client:
        health = client.get("/health")
        stocks = client.get("/api/v1/stocks")
        models = client.get("/api/v1/stocks/HDFCBANK.NS/models")
        missing = client.get("/api/v1/stocks/AAPL/prediction")
        indicators = client.get("/indicators/RSI")
        openapi = client.get("/openapi.json").json()

    assert health.status_code == 200
    assert health.json()["models_available"] == 15
    assert stocks.status_code == 200 and len(stocks.json()) == 15
    assert models.status_code == 200 and len(models.json()["models"]) == 6
    assert "untouched test" in models.json()["selection_policy"]
    assert missing.status_code == 404
    assert indicators.status_code == 404
    assert not any(path.startswith("/indicators/") for path in openapi["paths"])


def test_prediction_endpoint_uses_frozen_provider_fixture():
    histories, _ = load_snapshot()

    async def frozen(ticker):
        return histories[ticker]

    original = server.prediction_service
    server.prediction_service = PredictionService(server.registry, history_fetcher=frozen)
    try:
        with TestClient(server.app) as client:
            response = client.get("/api/v1/stocks/RELIANCE.NS/prediction")
    finally:
        server.prediction_service = original

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ticker"] == "RELIANCE.NS"
    assert payload["currency"] == "INR"
    assert payload["model"]["family"] == "extra_trees"
    assert payload["evaluation"]["baseline_outperformed_models"] is True
    assert payload["prediction_interval"]["nominal_coverage"] == 0.9
    assert payload["predicted_close"] > 0


def test_market_data_validation_and_mocked_compatibility_endpoints(monkeypatch):
    async def fake_data(ticker, period, interval):
        return [{"Date": "2026-11-23", "Close": 100.0, "ticker": ticker}]

    async def fake_quote(ticker):
        return {"ticker": ticker, "currentPrice": 100.0, "change": 1.0, "percentChange": 1.0}

    monkeypatch.setattr(server, "get_data", fake_data)
    monkeypatch.setattr(server, "get_quote", fake_quote)
    with TestClient(server.app) as client:
        data = client.get("/data?ticker=RELIANCE.NS&period=2y&interval=1d")
        quote = client.get("/quote?ticker=RELIANCE.NS")
        invalid = client.get("/data?ticker=RELIANCE.NS&period=730d&interval=1d")

    assert data.status_code == 200 and data.json()[0]["Close"] == 100.0
    assert quote.status_code == 200 and quote.json()["currentPrice"] == 100.0
    assert invalid.status_code == 422
