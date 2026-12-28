# CI Integration Readiness

- **`.github/workflows/postgresql-migration-check.yml`:** Remotely validated (run `52247363171`, `PostgreSQL 16.16`, **`1 passed in 1.77s`**). Note: identical file exists on `ci/pg16-migration-check` @ `632d609`.
- **`.github/workflows/ci-quality-gate.yml`:** Runs `frontend-quality` (`npm ci --legacy-peer-deps`, `tsc --noEmit`, `vitest run`, `next build`) and `backend-unit-regression` (`pytest backend/tests -q --no-cov`).
- **Note for CI Playwright E2E:** `frontend/e2e/live_authenticated.spec.ts` skips cleanly unless `E2E_LIVE_STACK=1` is set; unauthenticated `auth_and_tenant.spec.ts` runs standalone.
