# Backend & Frontend Regression Results
| Suite / Check | Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_final_rel.db python3 -m pytest backend/tests -q --no-cov` | **`371 passed, 4 skipped, 1454 warnings in 23.76s`** (exit `0`) |
| `cd frontend && npx vitest run` (`firebase@13.5.1`) | **`6 passed (6)`** (`2.47s`, exit `0`) |
| `cd frontend && npx tsc --noEmit` (`firebase@13.5.1`) | **Exit `0`** |
| `cd frontend && npm run build` (`firebase@13.5.1`) | **`17/17` static pages generated** (exit `0`) |
| `npm audit` | **`0 vulnerabilities`** (`0 critical, 0 high, 0 moderate, 0 low`) |
| `git diff --check` | **Exit `0`** |
| `artifacts_manifest.json` SHA-256 | **`27/27 MATCH, 0 MISMATCH`** |
