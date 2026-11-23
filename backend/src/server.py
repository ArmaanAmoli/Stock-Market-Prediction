import os
from contextlib import asynccontextmanager
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Query, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from api.predictions import PredictionService
from api.realtime import quote_websocket, shutdown_realtime
from api.registry import ModelRegistry
from api.schemas import HealthResponse, PredictionResponse, StockModels, StockSummary
from ml.config import STOCK_BY_TICKER
from utilities.yahooFinanceDataRetrival import get_data, get_quote


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry.health()  # Read the small manifest; do not preload estimators.
    yield
    await shutdown_realtime()


registry = ModelRegistry()
prediction_service = PredictionService(registry)
app = FastAPI(
    title="NSE Classical ML Stock Forecast API",
    version="1.0.0",
    description=(
        "Champion-only next-session adjusted-close inference for 15 NSE stocks. "
        "Experimental educational output; not financial advice."
    ),
    lifespan=lifespan,
)
origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["Content-Type", "Authorization"],
)


def supported_ticker(ticker: str) -> str:
    normalized = ticker.upper()
    if normalized not in STOCK_BY_TICKER:
        raise HTTPException(
            status_code=404,
            detail=f"Unsupported ticker {normalized}; use /api/v1/stocks for the supported watchlist",
        )
    return normalized


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> dict:
    return registry.health()


@app.get("/api/v1/stocks", response_model=list[StockSummary], tags=["predictions"])
def stock_catalog() -> list[dict]:
    return registry.stock_summaries()


@app.get("/api/v1/stocks/{ticker}/models", response_model=StockModels, tags=["predictions"])
def stock_models(ticker: str) -> dict:
    normalized = supported_ticker(ticker)
    return {
        "ticker": normalized,
        "selection_policy": (
            "Champion selected by development-only five-fold TimeSeriesSplit RMSE; "
            "the untouched test set was not used for selection. Only the champion is deployed."
        ),
        "models": registry.comparison(normalized),
    }


@app.get(
    "/api/v1/stocks/{ticker}/prediction",
    response_model=PredictionResponse,
    tags=["predictions"],
)
async def stock_prediction(ticker: str) -> dict:
    normalized = supported_ticker(ticker)
    return await prediction_service.get_prediction(normalized)


@app.get("/quote", tags=["market data"])
async def quote(ticker: str) -> dict:
    return await get_quote(supported_ticker(ticker))


@app.get("/data", tags=["market data"])
async def market_history(
    ticker: str,
    period: Literal["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"] = Query(default="1y"),
    interval: Literal["1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d", "5d", "1wk", "1mo", "3mo"] = Query(default="1d"),
) -> list[dict]:
    return await get_data(supported_ticker(ticker), period=period, interval=interval)


@app.websocket("/ws/quote")
async def quote_socket(websocket: WebSocket) -> None:
    await quote_websocket(websocket)


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "0") == "1",
    )
