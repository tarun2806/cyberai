# Phase 4 — Live PostgreSQL 16 Validation Report

## Execution Evidence

- **CI Workflow:** `.github/workflows/postgresql-migration-check.yml` (`postgres:16-alpine` service container)
- **Branch:** `ci/pg16-migration-check` (`main` untouched; not merged)
- **Commit:** `632d60956967998eb18c9f1490f74aaee9f47f7f`
- **GitHub Actions Run ID:** `52247363171`
- **URL:** https://github.com/tarun2806/cyberai/actions/runs/52247363171
- **Server:** `PostgreSQL 16.16 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit`
- **Result:**
  ```
  backend/tests/test_postgresql_tenant_migration.py::test_postgresql_full_migration_cycle_and_fk_integrity PASSED [100%]
  ======================== 1 passed, 16 warnings in 1.77s ========================
  ```

## Verified on Live PostgreSQL 16

1. Fresh migration `001 -> 007` and legacy `NULL` row seeding.
2. Upgrade `007 -> 008` with `alembic_version = ('008_phase43_tenant_fks',)`.
3. `information_schema` catalog check confirming all 4 FKs to `tenants.id` with `delete_rule = 'RESTRICT'`.
4. Legacy `NULL` `tenant_id` rows and pre-008 indexes preserved.
5. Valid tenant, membership, and tenant-owned inserts accepted across all 4 scoped tables.
6. Invalid non-null `tenant_id` rejected (`IntegrityError`) across all 4 scoped tables.
7. Referenced tenant deletion rejected (`IntegrityError`, `ON DELETE RESTRICT`).
8. Downgrade `008 -> 007` removed all 4 FKs while keeping rows intact.
9. Re-upgrade `007 -> 008` and idempotent re-run of `upgrade head` succeeded.

## Prior CI Failures Diagnosed & Fixed

- Run `52246374141` (`8f3f5f9`): `ModuleNotFoundError: No module named 'fastapi'` from `conftest.py` → fixed with `--noconftest`.
- Run `52247068669` (`85364e2`): `ModuleNotFoundError: No module named 'yaml'` in `app/config/loader.py` → fixed by adding `pyyaml>=6.0`.
- Run `52247363171` (`632d609`): **SUCCESS**.
