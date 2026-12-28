# Phase 6.2 — CI Browser Testing Validation

- **`.github/workflows/postgresql-migration-check.yml`** (remotely validated on `ci/pg16-migration-check` @ `632d609`):
  - GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) — **SUCCESS** (`PostgreSQL 16.16`, `1 passed, 16 warnings in 1.77s`).
- **`.github/workflows/ci-quality-gate.yml`** (local, unpushed):
  - Covers `frontend-quality` (`npm ci --legacy-peer-deps`, `tsc --noEmit`, `vitest run`, `next build`) and `backend-unit-regression` (`pytest backend/tests -q --no-cov`).
  - Playwright browser execution is validated locally via `npm --prefix frontend run test:e2e`; remote CI browser job can be added once a Firebase Auth Emulator + seeded backend test fixture is wired into GitHub Actions.
