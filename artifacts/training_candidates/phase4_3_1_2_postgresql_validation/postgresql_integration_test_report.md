# Phase 4.3.1.2 — PostgreSQL Integration Test Report

## New Test Suite Added

- **File:** `backend/tests/test_postgresql_tenant_migration.py`
- **Activation:** Environment variable `CYBERAI_PG_TEST_URL` (no hardcoded credentials, no dev/prod DB access).
- **Default behavior (when `CYBERAI_PG_TEST_URL` is unset):** Cleanly **skipped** (`1 skipped`), keeping the default SQLite pytest suite completely independent of PostgreSQL.
- **Isolation & cleanup:** Creates a unique temporary PostgreSQL database (`cyberai_mig_test_<random>`) per run and terminates connections + runs `DROP DATABASE IF EXISTS` in fixture teardown.

## Coverage When Enabled

1. Full migration chain `001 -> 007`
2. Seed legacy `NULL` `tenant_id` rows into all 4 scoped tables
3. Upgrade `007 -> 008`
4. Verify `information_schema` FK catalog entries (`tenants.id`, `delete_rule = 'RESTRICT'`)
5. Verify legacy `NULL` rows & pre-008 indexes preserved
6. Insert valid tenant, membership, and tenant-owned records into all 4 scoped tables
7. Assert invalid non-null `tenant_id` raises `IntegrityError` on all 4 scoped tables
8. Assert deleting referenced tenant raises `IntegrityError` (`ON DELETE RESTRICT`)
9. Downgrade `008 -> 007` and verify FKs removed & all 2 rows/table preserved
10. Re-upgrade `007 -> 008` + idempotent re-run of `upgrade head`

## Execution Result in This Environment

- `test_postgresql_tenant_migration.py`: **SKIPPED** (1 skipped — `CYBERAI_PG_TEST_URL` not set; live PostgreSQL unavailable).
- `python3 -m py_compile backend/tests/test_postgresql_tenant_migration.py`: Exit `0`.
- `git diff --check`: Exit `0`.
