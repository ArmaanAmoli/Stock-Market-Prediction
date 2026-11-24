# Frontend research dashboard

Next.js 16 + React 19 + strict TypeScript in `frontend/`. Use **pnpm only**. The responsive MarketLens interface uses Tailwind CSS 4, lightweight-charts, and Zod without a large UI framework.

## Commands

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev                 # http://localhost:3000
pnpm lint                # must pass without errors/warnings
pnpm build               # production TypeScript/build check
pnpm start               # serve that production build
```

Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL` using `.env.local`; safe examples are in `.env.example`. Defaults target local FastAPI on port 8000. `frontend/vercel.json` uses the frozen pnpm lockfile.

## Dashboard behavior

- `components/dashboard.tsx` loads the catalog/health registry, selects stocks, and coordinates research requests and URL deep links.
- `components/watchlist.tsx` provides searchable 15-stock navigation, best-effort quotes, connection status, and baseline-caution markers.
- `components/stock-chart.tsx` renders hourly/daily/weekly completed provider bars and a separate forecast price line. It never merges a live quote into a completed daily training bar.
- `components/prediction-panel.tsx` presents the point forecast, heuristic range, stale/cache state, model/data provenance, test metrics, and persistence warnings.
- `components/model-comparison.tsx` shows all six development/test records while allowing inference only from the deployed champion.
- `hooks/useQuoteStream.ts` owns one WebSocket with cleanup, bounded exponential reconnect, and a 60-second REST fallback. It does not accumulate handlers.
- `hooks/useStockResearch.ts` aborts superseded prediction/model requests and keeps independent error states.
- `lib/api.ts` validates API responses using schemas in `types/schemas.ts`; inferred shared types are in `types/types.ts`.

Legacy routes such as `/RELIANCE` redirect to `/?ticker=RELIANCE.NS`. Stock-selection buttons update that URL without a server navigation.

## Browser verification

With FastAPI on port 8000 and the frontend on port 3000:

```bash
pnpm exec playwright install chromium
pnpm test:browser
```

The script checks 15 watchlist rows, six model rows, prediction rendering, stock/interval switching, legacy deep links, mobile overflow, and browser errors. It writes actual desktop/mobile screenshots and `frontend-browser.json` to `reports/verification/`. Host browser libraries must be available; no system package installation is performed by project code.

## Deployment

Set the Vercel root directory to `frontend/`. Configure the production Render URL in both environment variables and use `wss://` for the WebSocket. Set the backend `FRONTEND_ORIGINS` to the exact Vercel origin. No frontend secrets are required; `NEXT_PUBLIC_*` values are public endpoint URLs.
