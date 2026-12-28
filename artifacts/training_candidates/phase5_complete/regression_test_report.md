# Phase 5 — Regression Test Report

| Check | Command / Evidence | Result |
|---|---|---|
| Frontend TypeScript | `npx --prefix frontend tsc --noEmit -p frontend/tsconfig.json` | Exit `0` (`5.5s`) |
| Frontend Production Build | `npm --prefix frontend run build` (Next.js `16.0.7` Turbopack) | Exit `0` (`17/17` pages) |
| Backend Full Suite | `python3 -m pytest backend/tests -q --no-cov` | **`328 passed, 4 skipped, 1422 warnings in 6.88s`** |
| Live PostgreSQL 16.16 CI | GitHub Actions run `52247363171` (`ci/pg16-migration-check` @ `632d609`) | **`1 passed, 16 warnings in 1.77s`** |
| Diff Check | `git diff --check` | Exit `0` |

Note: No frontend Jest/Playwright test runner is installed in `frontend/package.json`; automated frontend verification currently relies on `tsc --noEmit` and `next build`.
