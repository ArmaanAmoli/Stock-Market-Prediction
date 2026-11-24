# Development workflow

## Backend setup and tests

From the repository root:

```bash
cd backend
python3 -m venv backendvenv
backendvenv/bin/pip install -r requirement-dev.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 backendvenv/bin/python -m pytest -q
cd src
../backendvenv/bin/python server.py
```

The API listens on `0.0.0.0:8000` by default and honors `PORT`. Use `backend/.env.example` as the safe configuration template; never read or commit a local `.env`.

Dependencies are deliberately split:

- `requirement.txt`: production inference only;
- `requirement-training.txt`: data/training/notebook research;
- `requirement-dev.txt`: runtime plus tests;
- `requirement-report.txt`: report figures, tables, and PDF verification.

## Frontend setup and checks

Use **pnpm only**:

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
pnpm lint
pnpm build
```

Copy `frontend/.env.example` to `.env.local` for local endpoint overrides. Production browser verification requires the backend on port 8000 and a production Next.js server:

```bash
pnpm start
# in another terminal, with browser libraries already available:
pnpm test:browser
```

Do not install system browser dependencies automatically on a developer host.

## Reproduce an experiment (not required for the app)

Creating a new snapshot or experiment changes the active research lineage. Do not do this for a document-only build:

```bash
cd backend
backendvenv/bin/pip install -r requirement-training.txt
cd src
../backendvenv/bin/python -m ml.data
../backendvenv/bin/python -m ml.training --jobs 4
```

Research and serving must share `ml.features`; do not reimplement indicators separately in notebooks or endpoints. Preserve chronological selection, frozen test data, and baseline comparisons. Store experiment outputs under a new ID rather than overwriting old evidence.

## Build the technical report

From the repository root, with Tectonic 0.15.0 available:

```bash
backend/backendvenv/bin/python reports/build_report.py \
  --tectonic /path/to/tectonic
```

Use `--skip-figures` for edit-only iterations. The build writes `reports/Stock_Market_Prediction_Technical_Report.pdf` and `reports/verification/report.json`.

## Branching and pull requests

- Keep changes scoped to a branch and use granular commits.
- Suggested prefixes: `data/`, `model/`, `backend/`, `frontend/`, `docs/`, `fix/`, `chore/`.
- The project-completion stack is PR #9 → #10 → #11 → #12 → #13 → report PR #14. Follow the base branches shown on GitHub rather than rebasing a stacked branch casually.
- The later shadcn/ui redesign belongs in a separate frontend branch and PR, not in the report branch.
- Never commit virtual environments, `.env`, `__pycache__`, `.next`, `node_modules`, local experiment archives, or report compiler caches.

## Required change verification

Run the checks relevant to the change and disclose anything not run:

- shared ML/data code: backend tests plus affected artifact/feature checks;
- backend: full backend tests, startup/health, prediction and failure paths;
- frontend: lint, production build, and browser flows when presentation or interaction changes;
- deployment files: Docker build, default/custom port health, memory/model-cache checks;
- report: artifact generation, Tectonic compilation, PDF reference checks, and independent page rendering.
