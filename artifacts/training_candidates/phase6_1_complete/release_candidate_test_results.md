# Phase 6.1 — Release Candidate Test Results

| Check | Command / Source | Result |
|---|---|---|
| Frontend Unit Tests | `npm --prefix frontend run test:unit` (Vitest `4.1.12`) | **`6 passed (6)`** (`3.07s`) |
| Frontend TypeScript | `npm --prefix frontend run typecheck` | Exit `0` |
| Frontend Production Build | `npm --prefix frontend run build` (Next.js `16.5.3` Turbopack) | Exit `0` — **`17/17` static pages** (`808ms`) |
| Frontend `npm audit` | `npm --prefix frontend audit --json` | **`4 high, 0 critical, 0 moderate, 0 low`** (down from `25`) |
| Backend Regression | `python3 -m pytest backend/tests -q --no-cov` | **`328 passed, 4 skipped, 1422 warnings in 8.70s`** |
| Live PostgreSQL 16.16 CI | GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) (`ci/pg16-migration-check` @ `632d609`) | **`1 passed, 16 warnings in 1.77s`** |
| Auth Bypass Scan | `grep -rn "auth-bypass-token\|admin-default\|isAdmin = true" ...` | **CLEAN (0 matches)** |
| Diff Check | `git diff --check` | Exit `0` |
| Playwright E2E | `frontend/e2e/auth_and_tenant.spec.ts` | **NOT EXECUTED** (blocker: `@playwright/test` + Chromium + live test stack not installed) |
