# Architecture

Stock Market Prediction is a reproducible research and inference monorepo. The production system predicts the next observed NSE session's adjusted close; it does not place trades or provide investment advice.

## Repository layout

```text
stock-market-prediction/
├── frontend/                 Next.js 16 + React 19 + strict TypeScript (pnpm)
├── backend/
│   ├── src/ml/               Shared snapshots, features, models, and training
│   ├── src/api/              Typed API, registry, calendar, prediction, realtime
│   ├── models/               Fifteen compressed champion packages + manifests
│   └── tests/                Backend unit/integration tests
├── data/snapshots/           Immutable checksummed ten-year OHLCV CSVs
├── notebooks/                Executed reproducible research walkthrough
├── research/                 Observed experiment notes and interpretation
├── reports/
│   ├── metrics/              Candidate, model, prediction, and importance ledgers
│   ├── figures/              Generated research charts
│   ├── latex/                Editable technical-report source
│   └── verification/         Runtime, browser, CI, and PDF evidence
├── doc/                      Project documentation
├── Dockerfile                Lean non-root, single-worker API runtime
└── render.yaml               Deliberate, non-automatic Render deployment
```

## Offline research flow

```text
yfinance (auto-adjusted daily OHLCV)
  → validated immutable CSV snapshot + SHA-256 manifest
  → 38 shared causal features + next-observed-session log-return target
  → chronological 80% development / 20% untouched test
  → five development-only TimeSeriesSplit folds
  → six model families × 15 stocks (90 evaluations; 825 candidates)
  → metrics/predictions/importance ledgers
  → 15 development-selected, checksummed production champions
```

The production refit happens only after evaluation. All 90 fitted pipelines remain in a local gitignored archive; only champions are deployed.

## Online request flow

```text
GET /api/v1/stocks/{ticker}/prediction
  → supported-ticker validation
  → three years of recent yfinance daily bars (async worker thread)
  → exclude in-progress/future bars and invalid OHLCV rows
  → latest complete shared feature row
  → checksum + ticker + feature-order validation
  → lazy champion load through four-model LRU
  → predicted log return → adjusted close in INR
  → empirical residual interval + provenance + metrics + warnings
  → fresh / cached / stale typed response (503 if no usable fallback)
```

The server uses one Uvicorn worker and bounded numerical-library threads. Prediction responses use a 15-minute in-memory cache. Quote payloads use a shared 20-second cache; a cancellable task per ticker broadcasts every 30 seconds with exponential provider-failure backoff.

## Frontend flow

Next.js loads the catalog and registry health, selects a supported stock, and coordinates abortable prediction/model requests. Zod validates API responses. A single managed WebSocket supplies best-effort quotes with bounded reconnect and a 60-second REST fallback. Completed chart bars remain separate from live quotes and completed daily model inputs.

The dashboard exposes the forecast interval, persistence comparisons, stale-data warnings, model provenance, and all-six evaluation table. It never turns the output into a BUY/SELL instruction.

## Deployment boundary

The Docker image installs only production inference dependencies and runs as a non-root user. The dashboard is a static export published to GitHub Pages and the API runs as a Docker container on Render's free tier. That configuration is documented, but an actual hosted deployment is not claimed. See [deployment](deployment.md) and [known issues](known-issues.md).
