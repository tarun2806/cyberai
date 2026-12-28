# Phase 4 — Regression Test Report

| Suite | Command | Result |
|---|---|---|
| Complete backend SQLite suite | `python3 -m pytest backend/tests -q --no-cov` | **`328 passed, 4 skipped, 1422 warnings in 7.23s`** |
| Live PostgreSQL 16.16 CI suite | GitHub Actions run `52247363171` (`ci/pg16-migration-check` @ `632d609`) | **`1 passed, 16 warnings in 1.77s`** |
| Syntax & whitespace | `python3 -m py_compile ... && git diff --check` | Exit `0` |

## Skips in Local Run (4)

- 3 pre-existing skips in `backend/tests/test_model_evaluation.py` (`sss`).
- 1 intentional skip in `backend/tests/test_postgresql_tenant_migration.py` locally (`CYBERAI_PG_TEST_URL` unset; executed live in GitHub Actions run `52247363171`).

## Bug Fixed During Regression

- `backend/app/core/incident_search.py:368`: fixed `NameError` where `_record_search_metrics("success", total)` was called instead of `record_search_metrics("success", total)`.
