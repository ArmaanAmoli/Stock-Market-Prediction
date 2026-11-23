"""Shared, cancellable 30-second best-effort quote broadcasting."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

from fastapi import HTTPException, WebSocket, WebSocketDisconnect

from ml.config import STOCK_BY_TICKER
from utilities.yahooFinanceDataRetrival import get_quote

logger = logging.getLogger(__name__)
QUOTE_BROADCAST_SECONDS = 30
MAX_BACKOFF_SECONDS = 120

ticker_subscribers: dict[str, set[WebSocket]] = defaultdict(set)
fetcher_tasks: dict[str, asyncio.Task] = {}


async def fetch_and_broadcast(ticker: str) -> None:
    backoff = 5
    try:
        while ticker_subscribers[ticker]:
            try:
                payload = await get_quote(ticker)
                dead = set()
                for websocket in list(ticker_subscribers[ticker]):
                    try:
                        await websocket.send_json(payload)
                    except (WebSocketDisconnect, OSError, RuntimeError):
                        dead.add(websocket)
                ticker_subscribers[ticker].difference_update(dead)
                backoff = 5
                await asyncio.sleep(QUOTE_BROADCAST_SECONDS)
            except HTTPException as error:
                logger.warning("Quote refresh failed for %s: %s", ticker, error.detail)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
    except asyncio.CancelledError:
        raise
    finally:
        fetcher_tasks.pop(ticker, None)


def _stop_if_unused(ticker: str) -> None:
    if not ticker_subscribers[ticker]:
        task = fetcher_tasks.pop(ticker, None)
        if task:
            task.cancel()


async def quote_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    subscribed: set[str] = set()
    try:
        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict):
                await websocket.send_json({"type": "error", "detail": "Expected a JSON object"})
                continue
            action = message.get("action")
            ticker = str(message.get("ticker", "")).upper()
            if ticker not in STOCK_BY_TICKER or action not in {"subscribe", "unsubscribe"}:
                await websocket.send_json(
                    {"type": "error", "detail": "Unsupported ticker or subscription action"}
                )
                continue
            if action == "subscribe":
                if ticker not in subscribed:
                    subscribed.add(ticker)
                    ticker_subscribers[ticker].add(websocket)
                if ticker not in fetcher_tasks or fetcher_tasks[ticker].done():
                    fetcher_tasks[ticker] = asyncio.create_task(fetch_and_broadcast(ticker))
            else:
                subscribed.discard(ticker)
                ticker_subscribers[ticker].discard(websocket)
                _stop_if_unused(ticker)
    except WebSocketDisconnect:
        pass
    finally:
        for ticker in subscribed:
            ticker_subscribers[ticker].discard(websocket)
            _stop_if_unused(ticker)
        try:
            await websocket.close()
        except RuntimeError:
            pass


async def shutdown_realtime() -> None:
    tasks = list(fetcher_tasks.values())
    for task in tasks:
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    fetcher_tasks.clear()
    ticker_subscribers.clear()
