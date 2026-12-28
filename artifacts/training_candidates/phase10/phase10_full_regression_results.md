# Phase 10 — Full Regression Results
| Suite / Check | Actual Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_p10_full.db python3 -m pytest backend/tests -q --no-cov` | **`370 passed, 4 skipped, 1454 warnings in 25.52s`** (exit `0`) |
| `cd frontend && npx vitest run` *(Phase 9, unchanged frontend)* | **`6 passed (6)`** (`6.32s`, exit `0`) |
| `cd frontend && npx tsc --noEmit` *(Phase 9, unchanged frontend)* | **Exit `0`** |
| `cd frontend && npm run build` *(Phase 9, unchanged frontend)* | **`17/17` static pages generated** (exit `0`) |
| `git diff --check` | **Exit `0`** |
| `npm audit` | **`4 high, 0 critical, 0 moderate, 0 low`** |
| `artifacts_manifest.json` SHA-256 | **`27/27 MATCH, 0 MISMATCH`** |
