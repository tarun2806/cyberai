# Phase 6.1 — CI Quality Gate Validation

- **`.github/workflows/postgresql-migration-check.yml`** (remotely validated on `ci/pg16-migration-check` @ `632d609`):
  - GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) — **SUCCESS** (`PostgreSQL 16.16`, `1 passed, 16 warnings in 1.77s`).
- **`.github/workflows/ci-quality-gate.yml`** (locally created, **not yet pushed**):
  - `frontend-quality`: `npm ci --legacy-peer-deps`, `npx tsc --noEmit`, `npx vitest run`, `npm run build`.
  - `backend-unit-regression`: `pip install -r backend/requirements.txt`, `python -m pytest backend/tests -q --no-cov`.
  - Least-privilege `permissions: contents: read`; zero hardcoded secrets.
