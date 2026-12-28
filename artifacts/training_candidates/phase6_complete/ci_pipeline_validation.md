# Phase 6 — CI Pipeline Validation

## Workflows Present

1. **`.github/workflows/postgresql-migration-check.yml`** (pushed on `ci/pg16-migration-check` @ `632d609`):
   - **Live result:** GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) — **SUCCESS** (`1 passed, 16 warnings in 1.77s` on `PostgreSQL 16.16`).
2. **`.github/workflows/ci-quality-gate.yml`** (newly created locally, not yet pushed):
   - Job 1 (`frontend-quality`): `npm ci --legacy-peer-deps`, `npx tsc --noEmit`, `npx vitest run`, `npm run build`.
   - Job 2 (`backend-unit-regression`): `pip install -r backend/requirements.txt`, `python -m pytest backend/tests -q --no-cov`.
   - Least-privilege `permissions: contents: read`, zero secrets exposed, isolated from deployment.
