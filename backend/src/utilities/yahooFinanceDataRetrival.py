"""Small async yfinance adapter shared by REST, WebSockets, and inference."""

from __future__ import annotations

import asyncio
import math
import os
import time
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import HTTPException

_quote_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_quote_locks: dict[str, asyncio.Lock] = {}
QUOTE_CACHE_SECONDS = int(os.getenv("QUOTE_CACHE_SECONDS", "20"))


def _serialize_for_json(data):
    if isinstance(data, dict):
        return {key: _serialize_for_json(value) for key, value in data.items()}
    if isinstance(data, list):
        return [_serialize_for_json(item) for item in data]
    if isinstance(data, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(data).isoformat()
    if isinstance(data, (np.integer, np.floating)):
        data = data.item()
    if isinstance(data, float) and not math.isfinite(data):
        return None
    if isinstance(data, np.ndarray):
        return _serialize_for_json(data.tolist())
    return data


async def collect_data(
    ticker: str,
    interval: str,
    period: str,
    auto_adjust: bool = True,
) -> pd.DataFrame:
    stock = yf.Ticker(ticker)
    try:
        return await asyncio.to_thread(
            stock.history,
            period=period,
            interval=interval,
            auto_adjust=auto_adjust,
            actions=False,
            timeout=30,
        )
    except Exception as error:
        raise HTTPException(
            status_code=502, detail=f"Yahoo Finance could not provide history for {ticker}"
        ) from error


def format_data(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return frame
    data = frame.copy().reset_index()
    data.rename(columns={data.columns[0]: "Date"}, inplace=True)
    data["Date"] = data["Date"].apply(lambda value: pd.Timestamp(value).isoformat())
    return data


async def get_data(ticker: str, interval: str, period: str) -> list[dict]:
    frame = await collect_data(ticker=ticker, period=period, interval=interval)
    if frame is not None and not frame.empty:
        # Chart consumers cannot use partial provider rows with missing OHLC values.
        frame = frame.dropna(subset=["Open", "High", "Low", "Close"])
    if frame is None or frame.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for {ticker} with period={period} and interval={interval}",
        )
    return _serialize_for_json(format_data(frame).to_dict(orient="records"))


def _fetch_quote(ticker: str) -> dict[str, Any]:
    stock = yf.Ticker(ticker)
    fast_info = stock.fast_info
    current_price = fast_info.get("lastPrice") or fast_info.get("regularMarketPrice")
    previous_close = fast_info.get("previousClose") or fast_info.get(
        "regularMarketPreviousClose"
    )
    if current_price is None or previous_close is None:
        history = stock.history(period="5d", interval="1d", auto_adjust=True, actions=False)
        if len(history) < 2:
            raise ValueError(f"Insufficient quote history for {ticker}")
        current_price = float(history["Close"].iloc[-1])
        previous_close = float(history["Close"].iloc[-2])
    current_price = float(current_price)
    previous_close = float(previous_close)
    if not math.isfinite(current_price) or not math.isfinite(previous_close) or previous_close <= 0:
        raise ValueError(f"Invalid quote values for {ticker}")
    change = current_price - previous_close
    return {
        "ticker": ticker,
        "currentPrice": round(current_price, 4),
        "change": round(change, 4),
        "percentChange": round(change / previous_close * 100, 4),
    }


async def get_quote(ticker: str) -> dict[str, Any]:
    cached = _quote_cache.get(ticker)
    if cached and time.monotonic() - cached[0] < QUOTE_CACHE_SECONDS:
        return dict(cached[1])
    lock = _quote_locks.setdefault(ticker, asyncio.Lock())
    async with lock:
        cached = _quote_cache.get(ticker)
        if cached and time.monotonic() - cached[0] < QUOTE_CACHE_SECONDS:
            return dict(cached[1])
        try:
            quote = await asyncio.to_thread(_fetch_quote, ticker)
        except Exception as error:
            raise HTTPException(
                status_code=502, detail=f"Yahoo Finance could not provide a quote for {ticker}"
            ) from error
        _quote_cache[ticker] = (time.monotonic(), quote)
        return dict(quote)
