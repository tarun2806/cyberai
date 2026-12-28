# Phase 7.1 — Test & Regression Results

| Suite / Check | Actual Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_p71_verify.db python3 -m pytest backend/tests -q --no-cov` | **`362 passed, 4 skipped, 1435 warnings in 22.29s`** (exit `0`) |
| `backend/tests/test_phase71_remediation.py` | **`31 passed`** (included above) |
| `cd frontend && npx vitest run` | **`6 passed (6)`** (`7.28s`, exit `0`) |
| `cd frontend && npx tsc --noEmit` | **Exit `0`** |
| `artifacts/artifacts_manifest.json` SHA-256 verification | **`27/27 MATCH, 0 MISMATCH`** |
