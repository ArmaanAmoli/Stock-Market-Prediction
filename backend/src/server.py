import asyncio
from collections import defaultdict
from typing import Annotated

import uvicorn
import yfinance as yf
from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from utilities.yahooFinanceDataRetrival import *

ticker_subscribers: dict[str, list[WebSocket]] = defaultdict(list)
fetcher_tasks: dict[
    str, asyncio.Task
] = {}  # stores all the fetch_broadcast() running for different tickers


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all headers
)


async def fetch_and_broadcast(ticker: str):
    while True:
        payload = await get_quote(ticker)
        if not payload:
            continue
        payload["ticker"] = ticker
        dead = []  # Stores disconnected nodes
        for ws in ticker_subscribers[ticker]:
            try:
                # print(payload)
                await ws.send_json(payload)
            except (WebSocketDisconnect, OSError, RuntimeError) as e:
                dead.append(ws)
                print("Error in Fetch_broadcast: ", e)
        for ws in dead:
            ticker_subscribers[ticker].remove(ws)
        await asyncio.sleep(10)


def start_fetcher(ticker: str):
    if ticker not in fetcher_tasks:
        task = asyncio.create_task(
            fetch_and_broadcast(ticker)
        )  # create's a seprate thread to fetch a ticker continiously
        fetcher_tasks[ticker] = task


def stop_fetcher(ticker: str):
    if not ticker_subscribers[ticker]:  # Only pop if no subscribers left
        task = fetcher_tasks.pop(ticker, None)
        if task:
            task.cancel()
            print(f"[{ticker}] fetcher stopped")


@app.websocket("/ws/quote")
async def quote_ws(
    websocket: WebSocket,
):  # This endpoint just maintains the ticker_subscriber dictionary
    subscribed: set[str] = set()  # each user have their own subscribed set
    await websocket.accept()  # Initial Handshake request by client
    try:
        while True:
            # msg-example: {action:"subscribe" or "unsubscribe" , ticker: "AAPL"}
            msg = await websocket.receive_json()
            action = msg.get("action")
            ticker = msg.get("ticker", "").upper()
            if ticker == "" or ticker is None:
                continue

            if action == "subscribe":
                subscribed.add(ticker)
                ticker_subscribers[ticker].append(websocket)
                start_fetcher(ticker)
                # Here websocket is the user
            elif action == "unsubscribe":
                if ticker in subscribed:
                    subscribed.discard(ticker)
                if (
                    ticker in ticker_subscribers
                    and websocket in ticker_subscribers[ticker]
                ):
                    ticker_subscribers[ticker].remove(websocket)
                    stop_fetcher(ticker)

    except WebSocketDisconnect:
        for ticks in ticker_subscribers.items():
            if websocket in ticks:
                ticks[1].remove(websocket)
                stop_fetcher(ticks[0])
        print(f"Client disconnected {websocket}")

    finally:
        await websocket.close()
        # print("ws/quote")


# HTTP end points
@app.get("/indicators/EMA")
async def EMA_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
    timeperiod: int,
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = EMA_(data_df, timeperiod=timeperiod)
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the EMA data endpoint", e)


@app.get("/indicators/SMA")
async def SMA_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
    timeperiod: int,
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = SMA_(data_df, timeperiod=timeperiod)
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the SMA data endpoint", e)


@app.get("/indicators/RSI")
async def RSI_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
    timeperiod: int,
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = RSI_(data_df, timeperiod=timeperiod)
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the RSI data endpoint", e)


@app.get("/indicators/VOL")
async def VOL_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = VOL_(data_df)
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the VOL data endpoint", e)


@app.get("/indicators/OBV")
async def OBV_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = OBV_(data_df)
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the OBV data endpoint", e)


@app.get("/indicators/BBAND")
async def BBAND_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
    matype: int,
    timeperiod: int,
    stdUp: int,
    stdDown: int,
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = BBAND_(
            df=data_df,
            timeperiod=timeperiod,
            matype=matype,
            stdDown=stdDown,
            stdUp=stdUp,
        )
        return final_data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the BBAND data endpoint", e)


@app.get("/indicators/STOCH")
async def STOCH_endpoint(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
    fastk_period: int = 5,
    slowk_period: int = 3,
    slowk_matype: int = 0,
    slowd_period: int = 3,
    slowd_matype: int = 0,
):
    try:
        data = await collect_data(ticker=ticker, interval=interval, period=period)
        data_df = format_data(data)
        final_data = STOCH_(
            df=data_df,
            fastk_period=fastk_period,
            slowk_period=slowk_period,
            slowk_matype=slowk_matype,
            slowd_period=slowd_period,
            slowd_matype=slowd_matype,
        )
        return final_data

    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in STOCH data endpoint ", e)


@app.get("/data")
async def get_hourly_data(
    ticker: str,
    period: Annotated[
        str, Query(..., description="e.g., '1d', '5d', '1mo', '3mo', '1y', 'max'")
    ],
    interval: Annotated[
        str, Query(..., description="e.g., '1m', '5m', '1d', '1wk', '1mo'")
    ],
):
    try:
        data = await get_data(ticker=ticker, period=period, interval=interval)
        return data
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("Their was an error in the get_hourly_data fucntion", e)


@app.get("/quote")
async def get_quote(ticker: str):
    try:
        stock = yf.Ticker(ticker)
        # info =stock.info
        info = await asyncio.to_thread(lambda: stock.info)

        if info is None or "currentPrice" not in info:
            hist = stock.history(period="1d", interval="1m")
            if hist.empty:
                raise ValueError("No price data found for the ticker.")

            current_price = stock.fast_info["last_price"]
            prev_close = stock.fast_info["previous_close"]

        else:
            current_price = info.get("currentPrice")
            prev_close = info.get("previousClose")

        if not current_price:
            raise HTTPException(
                status_code=500, detail="failed to fetch current price"
            )

        change = current_price - prev_close
        per_change = (change / prev_close) * 100

        response = {
            "ticker": ticker,
            "currentPrice": round(current_price, 2),
            "change": round(change, 3),
            "percentChange": round(per_change, 3),
        }
        return response
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("server:app", host="localhost", port=8000, reload=True)
