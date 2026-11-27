# Deployment

The dashboard is a static site on **GitHub Pages** and the API is a **Docker container on Render's free tier**. Both are $0 at this project's scale.

```
Browser ──HTTPS──> GitHub Pages   https://armaanamoli.github.io/Stock-Market-Prediction/
   (static Next.js export, 2.7 MB)        │
                                          │ fetch + wss
                                          ▼
                         Render free web service (Docker)
                         https://nse-classical-ml-api.onrender.com
                         0.1 CPU / 512 MB RAM / 1 worker / LRU-4
                         ──> Yahoo Finance (live quotes + history)
```

## Runtime footprint

Production inference never trains models. `backend/requirement.txt` contains only API, data, calendar, and inference dependencies; research packages are separated into `requirement-training.txt` and test packages into `requirement-dev.txt`. The Docker build context excludes environments, notebooks, raw snapshots, experiment archives, reports, and frontend files.

The committed registry contains 15 compressed champion pipelines totaling about 3.87 MiB. The server reads the manifest at startup but lazy-loads estimators with a four-model LRU. Use one Uvicorn worker and one numerical-library thread.

Measured on this repository:

| Measure | Value |
| --- | --- |
| Docker image | 757 MB |
| Container RSS, idle | 94 MiB |
| Container RSS, after five predictions | 157 MiB |
| Server import time at startup | 1.2 s (scikit-learn is not imported until the first prediction) |
| Prediction latency | 0.32–1.66 s |
| Exported site | 2.7 MB, 18 prerendered pages |

The image is dominated by genuinely required wheels — scipy 139 MB, pandas 75 MB, scikit-learn 49 MB, numpy 70 MB, curl_cffi 41 MB. Replacing the calendar stack was rejected: it accounts for only 3.5 MB and carries correctness risk.

## Render (the API)

1. In Render, choose **New → Blueprint**, connect this repository, and apply `render.yaml`. The blueprint creates a free Docker web service named `nse-classical-ml-api` with `/health` as its health check.
2. Wait for the first deploy to finish and note the URL Render assigns. It is normally `https://nse-classical-ml-api.onrender.com`, but the name may already be taken — use the URL Render actually gives you.
3. The blueprint already sets `FRONTEND_ORIGINS=https://armaanamoli.github.io`, which is the CORS origin the Pages site sends. Add further origins as comma-separated values if you serve the dashboard from anywhere else. Do not use a wildcard origin with credentials.
4. Render supplies `PORT`; the container command uses it automatically. No database, disk, secret, or build-time training is required.

`autoDeploy` is enabled, so merging to `main` redeploys the API. Render caches the dependency layer by `backend/requirement.txt`, so a rebuild that does not change the requirements is fast.

### Free-tier limits to stay inside

| Limit | Value | How this project stays inside it |
| --- | --- | --- |
| CPU / RAM | 0.1 CPU, 512 MB | One worker, one thread per numerical library, 157 MiB peak RSS |
| Idle spin-down | 15 minutes | Left alone on purpose — see below |
| Instance hours | 750 per workspace per month | A keep-alive ping would burn roughly 720 of them, so there is none |
| Outbound bandwidth | 5 GB per month | The quote cache is 60 s and predictions are cached for 15 minutes |
| Build minutes | 500 per month | The dependency layer is cached; the pip cache lives in a BuildKit cache mount |
| Filesystem | Ephemeral | Nothing is written at runtime; the registry is baked into the image |

Without a payment method, exceeding the bandwidth allowance suspends the services for the rest of the month, and exceeding the build minutes disables new builds. Both are reasons to keep the outbound call rate low.

### The cold start is expected

A free instance that has been idle for 15 minutes is asleep. The next request wakes it, which takes about a minute, and Render serves a spin-up page rather than JSON in the meantime. The dashboard treats this as a normal state: it shows an animated waiting panel that explains the free-tier sleep, asks the visitor to please wait, and retries automatically for up to two minutes before offering a manual retry.

## GitHub Pages (the dashboard)

1. In the repository, open **Settings → Pages → Build and deployment** and set **Source** to **GitHub Actions**. Until this is set, the deployment workflow cannot read the site configuration.
2. Add two repository **variables** under **Settings → Secrets and variables → Actions → Variables → New repository variable**. They are public endpoint URLs, not secrets, so they belong in variables rather than secrets.

   | Name | Value |
   | --- | --- |
   | `NEXT_PUBLIC_API_URL` | `https://nse-classical-ml-api.onrender.com` |
   | `NEXT_PUBLIC_WS_URL` | `wss://nse-classical-ml-api.onrender.com/ws/quote` |

   Use the URL Render actually assigned if it differs. The workflow fails with a clear error when either variable is missing, rather than publishing a dashboard that points at `localhost`.
3. Merge to `main`. `.github/workflows/pages.yml` builds the static export and deploys it to Pages. The site appears at `https://armaanamoli.github.io/Stock-Market-Prediction/`.

The workflow reads the path prefix from the Pages configuration instead of hardcoding it, so the site keeps working if it moves to a user or organisation page.

### How the export works

`NEXT_OUTPUT=export` switches `next.config.ts` to `output: "export"`, and `NEXT_PUBLIC_BASE_PATH` sets the path prefix. The default build is unchanged, so local development and the regular CI job behave exactly as before.

The legacy `/TICKER` routes are prerendered for the 15 supported symbols with `generateStaticParams()`. Their redirect runs on the client, because a server-side `redirect()` does not survive a static export — Next.js prerenders it into an error shell — and because the client router applies the base path itself.

To reproduce the export locally:

```bash
cd frontend
NEXT_OUTPUT=export NEXT_PUBLIC_BASE_PATH=/Stock-Market-Prediction pnpm build
# output lands in frontend/out/
```

## Verifying a deployment

```bash
curl https://nse-classical-ml-api.onrender.com/health
curl https://nse-classical-ml-api.onrender.com/api/v1/stocks
curl https://nse-classical-ml-api.onrender.com/api/v1/stocks/RELIANCE.NS/prediction
```

Then open the Pages URL and confirm the dashboard loads, the header shows **Registry online**, and a stock can be selected. Provider failures must be visible as stale data or an explicit error, not hidden.

## Local production container

```bash
docker build -t nse-classical-ml-api .
docker run --rm -p 8000:8000 \
  -e FRONTEND_ORIGINS=http://localhost:3000 \
  nse-classical-ml-api
curl http://localhost:8000/health
```

Or use `docker compose up --build api`. The image needs BuildKit, which Docker uses by default and Render uses for every build.

## What has and has not been performed

The Docker image, the static export, the CORS preflight from the Pages origin, and the workflow definitions have all been built and exercised locally. **No hosted deployment has been performed or claimed.** The Render service and the Pages source setting are the two steps that need dashboard access, and the deployment is only real once it has been performed and checked from outside.
