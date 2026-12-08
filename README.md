# Stock Market Prediction — NSE Research System

## Project Members (Students)

- Armaan Amoli
- Aaditya Shrivastava
- Archi Jain
- Divyansh Singh Tomar

A reproducible next-session adjusted-close forecasting project for 15 NSE stocks. It combines immutable market-data snapshots, causal feature engineering, chronological classical-ML evaluation, a lightweight FastAPI inference service, and a responsive Next.js research dashboard.

> **Research use only.** The current models do not demonstrate a reliable trading advantage. Persistence has lower untouched-test RMSE for 13 of 15 stocks. Forecasts and empirical intervals are not financial advice or guaranteed prices.

## Implemented system

- **Data:** frozen ten-year auto-adjusted daily yfinance OHLCV snapshots with validation and SHA-256 manifests.
- **Features:** 38 own-stock lagged price, technical, candle, volume, and calendar inputs using completed bars only.
- **Research:** six model families, 825 development candidates, 90 stock-model evaluations, five chronological development folds, and an untouched final 20% test block.
- **Baselines:** persistence and historical-average returns reported alongside ML metrics; negative findings are retained.
- **Serving:** 15 compressed champion packages (3.87 MiB), integrity checks, lazy four-model LRU, 15-minute prediction cache, and fresh/cached/stale semantics.
- **Frontend:** strict TypeScript, Zod-validated API responses, responsive charts, forecast intervals, model comparison, provenance, and explicit warnings.
- **Report:** editable LaTeX, generated charts/tables, per-stock studies, and a compiled technical PDF.

## Repository guide

| Area | Contents |
|---|---|
| `backend/src/ml/` | Shared snapshot, feature, model, and training pipeline |
| `backend/src/api/` | Typed API, checked registry, predictions, calendar, and realtime quotes |
| `backend/models/` | Versioned production champion registry |
| `data/snapshots/` | Immutable checksummed training data |
| `frontend/` | Next.js research dashboard (pnpm) |
| `notebooks/` | Executed reproducible research walkthrough |
| `reports/metrics/` | Candidate, evaluation, prediction, and importance ledgers |
| `reports/latex/` | Editable technical-report source |
| `doc/` | Architecture, API, frontend, deployment, and workflow documentation |

## Quick start

### Backend

```bash
cd backend
python3 -m venv backendvenv
backendvenv/bin/pip install -r requirement-dev.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 backendvenv/bin/python -m pytest -q
cd src
../backendvenv/bin/python server.py
```

API documentation is available at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
pnpm install --frozen-lockfile
cp .env.example .env.local
pnpm dev
```

Open `http://localhost:3000` with the backend running on port 8000. Required verification commands are `pnpm lint` and `pnpm build`; see `doc/frontend.md` for browser tests.

### Technical report

With Tectonic 0.15.0 installed:

```bash
backend/backendvenv/bin/python reports/build_report.py \
  --tectonic /path/to/tectonic
```

The generated report is [`reports/Stock_Market_Prediction_Technical_Report.pdf`](reports/Stock_Market_Prediction_Technical_Report.pdf). Rebuilding it does not fetch data or retrain models.

## Observed experiment

- Snapshot: `20261123T161855497495Z`
- Experiment: `20261123T174735290039Z`
- Mean champion test MAPE: **1.055%**
- Mean directional accuracy: **48.92%**
- Mean empirical interval coverage: **92.38%** (descriptive, not guaranteed)
- Persistence wins development OOF RMSE for **12/15** stocks and test RMSE for **13/15** stocks

See [`research/classical-next-day-regression.md`](research/classical-next-day-regression.md) for per-stock results and interpretation boundaries.

## Deployment

The dashboard is a static site on GitHub Pages and the API is a Docker container on Render's free tier. Both are $0 at this project's scale.

```text
Browser ──HTTPS──> GitHub Pages   https://armaanamoli.github.io/Stock-Market-Prediction/
   (static Next.js export, 2.7 MB)        │
                                          │ fetch + wss
                                          ▼
                         Render free web service (Docker)
                         https://nse-classical-ml-api.onrender.com
                         0.1 CPU / 512 MB RAM / 1 worker / LRU-4
```

The free instance sleeps after 15 minutes without traffic and takes about a minute to restart. The dashboard treats that as a normal state: it shows an animated waiting panel, asks the visitor to please wait, and retries automatically.

Two steps need dashboard access: creating the Render blueprint from `render.yaml`, and switching **Settings → Pages → Source** to GitHub Actions. The full walkthrough, including the repository variables the Pages workflow reads, is in [`doc/deployment.md`](doc/deployment.md).

## Documentation

Start with [`doc/README.md`](doc/README.md). Local production runtime and browser checks are recorded under `reports/verification/`; **no hosted public deployment is claimed**.
