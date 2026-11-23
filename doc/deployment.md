# Lightweight deployment

## Runtime footprint

Production inference never trains models. `backend/requirement.txt` contains only API, data, calendar, and inference dependencies; research packages are separated into `requirement-training.txt` and test packages into `requirement-dev.txt`. The Docker build context excludes environments, notebooks, raw snapshots, experiment archives, reports, and frontend files.

The committed registry contains 15 compressed champion pipelines totaling about 3.87 MiB. The server reads the manifest at startup but lazy-loads estimators with a four-model LRU. Use one Uvicorn worker and one numerical-library thread.

## Render (primary path)

1. Land the stacked PRs in their documented order so `main` contains the registry and Dockerfile.
2. In Render, create a **Blueprint Instance** from `render.yaml`, or create a Docker web service using the repository root.
3. Use the free plan, Docker runtime, `./Dockerfile`, and `/health` as the health check.
4. Set `FRONTEND_ORIGINS` to the exact Vercel production origin (and a preview origin only if desired). Do not use wildcard origins with credentials.
5. Render supplies `PORT`; the container command uses it automatically. No database, disk, secret, or build-time training is required.
6. After deployment, check `/health`, `/api/v1/stocks`, and one `/api/v1/stocks/RELIANCE.NS/prediction` response. Provider failures must be visible as stale data or an explicit error, not hidden.

`autoDeploy` is disabled in the blueprint so deployment is a deliberate action after review.

## Vercel frontend

Set these variables in the Next.js project:

```text
NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com
NEXT_PUBLIC_WS_URL=wss://<your-render-service>.onrender.com/ws/quote
```

Deploy `frontend/` as the root directory with pnpm. For local development, copy `frontend/.env.example` to `frontend/.env.local`.

## Local production container

```bash
docker build -t nse-classical-ml-api .
docker run --rm -p 8000:8000 \
  -e FRONTEND_ORIGINS=http://localhost:3000 \
  nse-classical-ml-api
curl http://localhost:8000/health
```

Or use `docker compose up --build api`. Actual hosted deployment is intentionally not claimed until it is performed and externally verified.
