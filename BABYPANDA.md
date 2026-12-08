# BABYPANDA.md — agent instructions for this repository

Rules for coding agents working in this repo. Project documentation lives in
[`doc/`](doc/README.md); keep it in sync with your changes.

## Where work goes

| Path | Purpose |
|---|---|
| `notebooks/`, root `*.ipynb` | Research: new models, strategies, data wrangling. Experimental only. |
| `backend/src/` | FastAPI server + production indicator/ML code. Only notebook-proven code gets ported here. |
| `frontend/src/` | Next.js app (see frontend rules). |
| `research/` | Markdown notes on strategies/models tried. |
| `reports/` | Report material: plots, model metrics, strategy explanations. |
| `doc/` | Project docs. Update the relevant file in the same change as any API/feature change. |

## Backend rules (`backend/`, FastAPI, Python 3.12)

- Deps file is `backend/requirement.txt` (singular — keep the name). Venv name: `backendvenv`.
  Run the server from `backend/src/` with `python server.py` (uvicorn on `localhost:8000`, interactive docs at `/docs`).
- Import explicitly. `server.py` currently does `from utilities.yahooFinanceDataRetrival import *` — replace with named imports when you touch that file.
- Endpoints must fail loudly: raise `HTTPException(status_code=..., detail=...)`. Never `print()` an error and return `None` — every `/indicators/*` endpoint currently does this; fix the ones you touch.
- `server.py` defines an endpoint function named `get_quote`, which shadows the cached `get_quote` from the utilities module. Don't add more shadowing; when editing either, rename one of them.
- Blocking `yfinance` calls must run via `asyncio.to_thread(...)` (follow the existing endpoints).
- Reuse `backend/src/utilities/yahooFinanceDataRetrival.py`: `collect_data`, `format_data`, cached `get_quote` (15 s TTL), `_serialize_for_json`, and indicators `EMA_`, `SMA_`, `RSI_`, `VOL_`, `OBV_`, `BBAND_`, `STOCH_`. Add new indicators there, not in `server.py`.
- Backend indicators use **TA-Lib** (`import talib`). Notebooks use the `ta` package — when porting notebook code, rewrite indicator calls to the `talib` style already in the utilities file.
- Serialize pandas/numpy values with `_serialize_for_json` before returning from an endpoint.
- Never read, print, log, or commit `backend/.env`. It is currently tracked in git; if your task involves git hygiene, run `git rm --cached backend/.env` and add `.env` to the root `.gitignore`.

## Frontend rules (`frontend/`, Next.js 16 + React 19 + TypeScript)

- Use **pnpm only** (`pnpm dev`, `pnpm lint`, `pnpm build`). Never npm/yarn; the lockfile is `pnpm-lock.yaml`.
- Import via the `@/` alias (`@/lib/...` → `src/...`). Put shared types in `src/types/types.ts` and zod schemas in `src/types/schemas.ts` (currently empty) instead of inline validation.
- Never hardcode API URLs. Use `process.env.NEXT_PUBLIC_API_URL` and `process.env.NEXT_PUBLIC_WS_URL` (defaults: `http://localhost:8000`, `ws://127.0.0.1:8000/ws/quote`). `src/lib/fetchData.ts` and `src/app/[slug]/page.tsx` currently hardcode them — fix when you touch those files.
- Every `useEffect` needs a correct dependency array and a cleanup when it registers handlers/listeners. `useTicker` in `src/hooks/tickerHook.tsx` has neither, so handlers accumulate in `wsManager` on every render — fix when you touch it.
- `wsManager` (`src/lib/webSockets.ts`) is a singleton. Known bugs to fix when touching it: `disconnect()` returns early when `reconnectTimer` is null (socket never closes), and `handleReconnection` reads the `shouldReconnect` parameter instead of `wsCon.shouldReconnect`.
- Before finishing any frontend change: `pnpm lint` and `pnpm build` must both pass.

## Git rules

- Branch naming (from README): `model/<model-name>/<purpose>` for new models, `data/cleaning/<purpose>` / `data/analysis/<purpose>` for data work. No spaces.
- Open a PR to `main` with a detailed description of what changed and why.
- Never commit venvs (`backendvenv/`, `notebookvenv/`), `__pycache__/`, `.env`, `.ipynb_checkpoints/`.

## Verify before claiming done

- Backend: from `backend/src/` with the venv active, at minimum `python -c "import server"` must succeed. If you changed endpoints, boot `python server.py` and curl one, e.g. `curl "http://localhost:8000/quote?ticker=RELIANCE.NS"`. Run `pytest` if you add tests.
- Frontend: `pnpm lint` and `pnpm build` must pass.
- Docs: if you changed an endpoint, component, or workflow, update the matching file in `doc/` in the same change.
- Report only what you actually ran and observed; distinguish facts from assumptions. If two reasonable designs exist, ask one concrete question instead of guessing.
