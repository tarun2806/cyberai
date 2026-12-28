# Final Regression Results

| Check | Command / Source | Result |
|---|---|---|
| Disposable E2E Seed Smoke Test | `DATABASE_URL=sqlite:////tmp/cyberai_e2e_smoke.db python3 backend/scripts/seed_e2e_tenants.py` | Exit `0` |
| Backend Full Suite | `python3 -m pytest backend/tests -q --no-cov` | **`330 passed, 4 skipped, 1430 warnings in 7.62s`** |
| Frontend Unit Tests | `npm --prefix frontend run test:unit` (Vitest `4.1.12`) | **`6 passed (6)`** (`2.72s`) |
| Frontend TypeScript | `npm --prefix frontend run typecheck` | Exit `0` |
| Frontend Build | `npm --prefix frontend run build` (Next.js `16.5.3`) | Exit `0` (`17/17` static pages) |
| Playwright Chromium E2E | `npm --prefix frontend run test:e2e` | **`3/3 passed`** |
| Frontend `npm audit` | `npm --prefix frontend audit` | **`4 high, 0 critical, 0 moderate, 0 low`** |
| Live PostgreSQL 16.16 CI | GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) | **`1 passed, 16 warnings in 1.77s`** |
| Diff Check | `git diff --check` | Exit `0` |
