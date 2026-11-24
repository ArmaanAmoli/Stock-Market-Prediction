# MarketLens frontend

Responsive Next.js dashboard for the classical NSE stock-price research project. It includes a live 15-stock watchlist, historical charts, next-session forecasts, empirical intervals, model comparisons, and explicit persistence-baseline warnings.

## Run locally

Start the backend on port 8000, then:

```bash
cp .env.example .env.local
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:3000. The default environment points to the local FastAPI server. Use `wss://` and the deployed HTTPS API origin in production.

## Verify

```bash
pnpm lint
pnpm build
pnpm start
```

With local frontend/backend servers running, `pnpm test:browser` also performs a real Playwright smoke test and saves screenshots under `../reports/verification/`.

## Deploy

Use `frontend/` as the Vercel root directory. The included `vercel.json` runs `pnpm install --frozen-lockfile` and `pnpm build`. Configure `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL`, then set the backend `FRONTEND_ORIGINS` to the Vercel origin.

This interface is educational research, not financial advice or an exchange-real-time terminal.
