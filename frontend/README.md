# MarketLens frontend

A minimalist dark NSE research terminal built with Next.js 16, React 19, strict TypeScript, Tailwind CSS 4, and **shadcn/ui + Radix UI**. Inter and JetBrains Mono provide readable interface and numerical typography.

## Product surfaces

- Compact 15-stock watchlist with symbol search, sector filters, quotes, and baseline cautions.
- Desktop application shell and accessible mobile stock browser.
- `Ctrl/Cmd + K` command menu for stock navigation, refresh, methodology, and API links.
- Overview workspace with completed-bar candlesticks, empirical forecast range, evaluation KPIs, persistence comparison, and model provenance.
- Models workspace with all six development/test records and an explicit development-only selection policy.
- Methodology workspace with the five-stage research protocol, active registry IDs, and interpretation boundaries.

The interface uses neutral zinc surfaces, restrained borders, and a single emerald accent—no gradients, glow effects, trading prompts, or marketing hero.

## Run locally

Start the backend on port 8000, then:

```bash
cp .env.example .env.local
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:3000. Defaults target the local FastAPI server. Use HTTPS/WSS origins in production.

## Verify

```bash
pnpm lint
pnpm build
pnpm test:browser:managed
```

The managed browser command starts a production Next.js server and runs real Playwright checks against the backend on port 8000. It has a **300-second outer deadline**, 45-second startup limit, 240-second inner test limit, and process-group cleanup on success or failure. It refuses to start if port 3000 is already occupied.

The test covers 15 stocks, six model rows, stock/interval switching, command search, methodology, deep links, mobile navigation, horizontal overflow, console/page errors, and axe WCAG 2.1 A/AA serious/critical violations. Actual desktop, model, and mobile screenshots plus `frontend-browser.json` are written to `../reports/verification/`.

If the backend is already running separately, `pnpm test:browser` runs only the browser script. Host browser libraries must already be installed; project scripts never install system packages automatically.

## Structure

- `components/ui/`: shadcn/Radix design-system primitives.
- `components/research/`: application header, command menu, KPI/methodology views, and error states.
- `components/`: stock, forecast, model, watchlist, and workspace composition.
- `hooks/`: abortable research requests and managed quote streaming.
- `lib/api.ts` + `types/schemas.ts`: typed Zod-validated API boundary.

## Deploy

Use `frontend/` as the Vercel root directory. `vercel.json` installs with the frozen pnpm lockfile and runs the production build. Configure `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL`, then set backend `FRONTEND_ORIGINS` to the exact Vercel origin.

This interface is educational research, not financial advice or an exchange-real-time terminal. No hosted deployment is claimed by this branch.
