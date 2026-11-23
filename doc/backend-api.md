# Lightweight backend API

Run from `backend/src/` with `python server.py`, or run the root Docker image. OpenAPI documentation is at `/docs`. The service covers exactly the 15 tickers returned by the catalog; unsupported symbols receive 404.

## System and ML endpoints

### `GET /health`

Reads only the registry manifest and reports experiment/snapshot IDs, available and currently loaded model counts, and artifact bytes. Startup does not preload estimators.

### `GET /api/v1/stocks`

Returns the supported stock catalog, selected champion family, and whether persistence outperformed the ML models in development.

### `GET /api/v1/stocks/{ticker}/models`

Returns six development and untouched-test metric records for the selected stock. Champions are selected using only development `TimeSeriesSplit` RMSE; only champions can perform inference.

### `GET /api/v1/stocks/{ticker}/prediction`

Fetches three years of recent daily data through yfinance, removes in-progress or unusable trailing bars, calculates the shared causal features, and performs champion-only inference. Successful responses contain:

- latest completed close, predicted close, absolute/percentage change;
- expected target NSE session and actual market-data cutoff;
- empirical 90% lower/upper interval and observed test coverage;
- model family, parameters, training time, and training-data cutoff;
- development/test metrics and persistence comparisons;
- `fresh`, `cached`, or `stale` status, timestamps, warnings, and educational disclaimer.

Successful responses are cached for 15 minutes. If a refresh fails, an existing cached prediction is explicitly marked stale. Without a usable cache, the endpoint returns 503. Missing internal provider rows and model integrity failures are not silently repaired.

The expected NSE date uses `pandas_market_calendars`; exceptional exchange closures/sessions can differ from any static calendar.

## Compatibility market-data endpoints

### `GET /quote?ticker=RELIANCE.NS`

Best-effort Yahoo quote with a 20-second shared cache:

```json
{"ticker":"RELIANCE.NS","currentPrice":1351.0,"change":-26.5,"percentChange":-1.9238}
```

### `GET /data?ticker=RELIANCE.NS&period=2y&interval=1d`

Returns OHLCV records with ISO `Date` values. Null-OHLC provider rows are omitted. Valid periods are `1d`, `5d`, `1mo`, `3mo`, `6mo`, `1y`, `2y`, `5y`, `10y`, `ytd`, and `max`; supported intervals include common intraday values plus `1d`, `5d`, `1wk`, `1mo`, and `3mo`. Yahoo interval limits still apply. Empty data returns 404 and provider failures return 502.

### `WS /ws/quote`

Client messages:

```json
{"action":"subscribe","ticker":"RELIANCE.NS"}
{"action":"unsubscribe","ticker":"RELIANCE.NS"}
```

One shared task per ticker broadcasts every 30 seconds. Tasks stop without subscribers and back off exponentially after provider failures. This is delayed, best-effort Yahoo data, not a guaranteed exchange-real-time feed.

## Removed legacy surface

The seven `/indicators/*` endpoints and their TA-Lib dependency were removed after the frontend stopped using them. No online training, database, authentication, or arbitrary model-selection endpoint exists.

## Error semantics

- 404: unsupported ticker or no provider history
- 422: invalid period/interval or malformed request
- 502: Yahoo quote/history provider failure
- 503: prediction unavailable with no cached fallback

API errors use FastAPI `HTTPException` responses rather than HTTP 200 with `null`.
