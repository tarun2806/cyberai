# Phase 7.2 — Test & Artifact Integrity Results

| Suite / Check | Actual Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_p72_full.db python3 -m pytest backend/tests -q --no-cov` | **`366 passed, 4 skipped, 1442 warnings in 28.31s`** (exit `0`) |
| `backend/tests/test_phase72_evidence_lifecycle.py` | **`4 passed`** (included above) |
| `cd frontend && npx vitest run` | **`6 passed (6)`** (`5.74s`, exit `0`) |
| `cd frontend && npx tsc --noEmit` | **Exit `0`** |
| `artifacts/artifacts_manifest.json` SHA-256 verification | **`27/27 MATCH, 0 MISMATCH`** |
