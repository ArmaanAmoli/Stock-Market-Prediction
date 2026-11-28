# Frontend research terminal

Next.js 16 + React 19 + strict TypeScript in `frontend/`. Use **pnpm only**. The minimalist dark MarketLens terminal uses **shadcn/ui**, Radix UI, Tailwind CSS 4, lightweight-charts, Zod, Inter, and JetBrains Mono.

## Commands

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev                 # http://localhost:3000
pnpm lint                # must pass without errors/warnings
pnpm build               # production TypeScript/build check
pnpm test:browser:managed # bounded production browser verification
```

Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL` using `.env.local`; safe examples are in `.env.example`. Defaults target local FastAPI on port 8000. `NEXT_PUBLIC_BASE_PATH` sets the path prefix when the dashboard is served from a sub-path, such as a GitHub Pages project site.

## Dashboard behavior

- `components/dashboard.tsx` composes the terminal and coordinates selected stock, workspace tabs, research requests, and URL deep links.
- `components/research/app-header.tsx` provides the compact utility header and mobile stock browser.
- `components/research/command-menu.tsx` provides `Ctrl/Cmd + K` stock search and workspace commands.
- `components/watchlist.tsx` provides symbol/sector filters, best-effort quotes, connection status, and persistence cautions.
- `components/stock-chart.tsx` renders hourly/daily/weekly completed provider bars and a separate forecast price line. It never merges a live quote into a completed daily training bar.
- `components/prediction-panel.tsx` presents the point forecast, heuristic range, stale/cache state, model/data provenance, test metrics, and persistence warnings.
- `components/model-comparison.tsx` shows all six development/test records while allowing inference only from the deployed champion.
- `components/research/methodology-panel.tsx` exposes the research protocol, registry identifiers, and interpretation boundaries.
- `components/ui/` contains the shadcn/Radix primitives and `lib/utils.ts` contains the shared `cn` class merger.
- `hooks/useQuoteStream.ts` owns one WebSocket with cleanup, bounded exponential reconnect, and a 60-second REST fallback.
- `hooks/useStockResearch.ts` aborts superseded prediction/model requests and keeps independent error states.
- `lib/api.ts` validates API responses using schemas in `types/schemas.ts`; inferred shared types are in `types/types.ts`.

Legacy routes such as `/RELIANCE` redirect to `/?ticker=RELIANCE.NS`. The redirect runs on the client, so it works in a static export and keeps the base path. Stock-selection buttons update that URL without a server navigation. The three workspaces are Overview, Models, and Methodology.

## Browser verification

With FastAPI on port 8000 and no other process on port 3000:

```bash
pnpm build
pnpm test:browser:managed
```

The managed command has a 300-second outer deadline and guarantees process-group cleanup. It starts `next start`, waits at most 45 seconds for readiness, and gives the browser script at most 240 seconds. On hosts that require a custom browser library path, provide `LD_LIBRARY_PATH` in the environment; do not run automatic system dependency installation.

The script checks 15 watchlist rows, six model rows, prediction rendering, stock/interval switching, command search, methodology, legacy deep links, mobile stock selection, horizontal overflow, browser errors, and axe WCAG 2.1 A/AA serious/critical violations. It writes actual desktop/model/mobile screenshots and `frontend-browser.json` to `reports/verification/`.

## Deployment

The dashboard is published to GitHub Pages as a static export. `.github/workflows/pages.yml` builds it on every push to `main` and deploys it; `NEXT_OUTPUT=export` switches the build to `output: "export"` and `NEXT_PUBLIC_BASE_PATH` sets the path prefix.

Configure the production Render URL in both `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL` (using `wss://` for the WebSocket), and set the backend `FRONTEND_ORIGINS` to the exact Pages origin. No frontend secrets are required; `NEXT_PUBLIC_*` values are public endpoint URLs. No hosted deployment is claimed by this branch.
