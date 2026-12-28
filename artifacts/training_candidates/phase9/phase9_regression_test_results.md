# Phase 9 — Regression Test Results
| Suite / Check | Actual Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_p9_full.db python3 -m pytest backend/tests -q --no-cov` | **`370 passed, 4 skipped, 1454 warnings in 27.99s`** (exit `0`) |
| `cd frontend && npx vitest run` | **`6 passed (6)`** (`6.32s`, exit `0`) |
| `cd frontend && npx tsc --noEmit` | **Exit `0`** |
| `cd frontend && npm run build` | **`17/17` static pages generated** (exit `0`) |
| `git diff --check` | **Exit `0`** |
| `artifacts_manifest.json` SHA-256 | **`27/27 MATCH, 0 MISMATCH`** |
