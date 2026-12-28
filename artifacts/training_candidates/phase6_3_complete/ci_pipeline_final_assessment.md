# Phase 6.3 — CI Pipeline Final Assessment

- **`.github/workflows/postgresql-migration-check.yml`:** Remotely validated on `ci/pg16-migration-check` @ `632d609` (run `52247363171`, **SUCCESS**).
- **`.github/workflows/ci-quality-gate.yml`:** Present locally (not pushed per Phase 6.3 restriction); covers `npm ci --legacy-peer-deps`, `tsc --noEmit`, `vitest run`, `next build`, and `pytest backend/tests -q --no-cov`.
- **Follow-up:** Add a CI job with `firebase.json` Auth Emulator + seeded backend once authenticated Playwright E2E scenarios are wired.
