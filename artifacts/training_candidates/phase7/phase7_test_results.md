# Phase 7 — Test & Regression Results

- **Date (UTC):** 2026-12-28
- **HEAD:** `8239a438b17e5740bf7e4bb80376f320c38182da` (`main`)

| Suite / Command | Result |
|---|---|
| `DATABASE_URL=sqlite:////tmp/cyberai_p7_test.db python3 -m pytest backend/tests -q --no-cov` | **`331 passed, 4 skipped, 1434 warnings in 18.70s`** (exit `0`) |
| `cd frontend && npx vitest run` | **`6 passed (6)`** (`743ms`, exit `0`) |
| `cd frontend && npx tsc --noEmit` | **Exit `0`** (zero TypeScript errors) |
| Manifest SHA-256 verification (`artifacts/artifacts_manifest.json`) | **`27/27 MATCH`** |
| GitHub Actions `CyberAI Quality Gate` (`8239a43`, Run `52313842163`) | **Both jobs `success`** |
| GitHub Actions `PostgreSQL Migration & Tenant Integrity Check` (`680eb7b`, Run `52262798147`) | **`success`** |

> **Note:** Skipped pytest tests (`4`) are the `3` legacy model-evaluation tests (`test_model_evaluation.py`) and `1` live PostgreSQL test (`test_postgresql_tenant_migration.py`, verified separately in GitHub Actions Run `52262798147`).
> **Note:** Live 22-scenario Playwright suite ran separately earlier (`15 passed, 7 failed` — 6 blocked on local Docker/Redis offline, 1 logout timing check).
