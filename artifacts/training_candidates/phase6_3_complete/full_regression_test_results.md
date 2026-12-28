# Phase 6.3 — Full Regression Test Results

| Gate | Command / Evidence | Result |
|---|---|---|
| Frontend Unit Tests | `npm --prefix frontend run test:unit` (Vitest `4.1.12`) | **`6 passed (6)`** (`2.61s`) |
| Frontend TypeScript | `npm --prefix frontend run typecheck` | Exit `0` |
| Frontend Production Build | `npm --prefix frontend run build` (Next.js `16.5.3` Turbopack) | Exit `0` — **`17/17` static pages** (`761ms`) |
| Playwright Chromium E2E | `npm --prefix frontend run test:e2e` | **`3 passed (5.2s)`** (Exit `0`) |
| Frontend `npm audit` | `npm --prefix frontend audit` | **`4 high, 0 critical, 0 moderate, 0 low`** (single `firebase@12.8.0` gRPC chain) |
| Backend Full Suite | `python3 -m pytest backend/tests -q --no-cov` | **`330 passed, 4 skipped, 1430 warnings in 7.27s`** |
| Audit Hash-Chain Tamper Test | `backend/tests/test_phase63_audit_and_idor.py` | **`2/2 passed`** |
| Live PostgreSQL 16.16 CI | GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) (`ci/pg16-migration-check` @ `632d609`) | **`1 passed, 16 warnings in 1.77s`** |
| Diff Check | `git diff --check` | Exit `0` |
