# Phase 4.3.1 — Disposable SQLite Migration Verification

## Test Environment

- Python: `3.14.0`
- SQLite: `3.50.4`
- Target DB: fresh temporary directory via `tempfile.TemporaryDirectory(prefix="cyberai_mig_test_")`
- Existing databases (`./backend/data/cyberai.db`, `./data/cyberai.db`) were **never** modified or migrated.

## Executed Steps and Results

| Step | Operation | Result |
|---|---|---|
| 1 | `alembic upgrade 006_phase5_search` from empty DB (`001 -> 002 -> 003 -> 004 -> 005 -> 006`) | PASS (`alembic_version = [('006_phase5_search',)]`) |
| 2 | Insert representative legacy rows in `threat_events`, `incidents`, `incident_notes`, `soar_actions` | PASS (1 row each, no `tenant_id` column yet) |
| 3 | `alembic upgrade head` (`006 -> 007_phase43_multi_tenant`) | PASS |
| 4 | Inspect created tables, nullable `tenant_id`, indexes, and FKs | PASS for tables/columns/indexes; **PARTIAL** for FKs on the 4 scoped tables (`fks=[]`) |
| 5 | Verify legacy rows preserved with `tenant_id IS NULL` | PASS (all 4 tables: `total=1, non_null_tenant_id=0`) |
| 6 | Insert valid `tenants` and `user_tenant_memberships` rows | PASS |
| 7 | Duplicate `(user_id, tenant_id)` insert | PASS (`IntegrityError: UNIQUE constraint failed: user_tenant_memberships.user_id, user_tenant_memberships.tenant_id`) |
| 8 | Invalid `user_tenant_memberships.tenant_id` insert (`PRAGMA foreign_keys = ON`) | PASS (`IntegrityError: FOREIGN KEY constraint failed`) |
| 9 | Invalid `incidents.tenant_id` insert (`PRAGMA foreign_keys = ON`) | **NOT ENFORCED** at DB level (`007` omitted FK on scoped tables) |
| 10 | `alembic downgrade 006_phase5_search` | PASS (`tenants`, `user_tenant_memberships`, and all 4 `tenant_id` columns removed) |
| 11 | Re-apply `alembic upgrade head` (`006 -> 007`) | PASS (all 4 tables: `total=1, non_null_tenant_id=0`; `alembic_version = [('007_phase43_multi_tenant',)]`) |
| 12 | Re-run `alembic upgrade head` (idempotency check) | PASS |

## Verified Indexes on New Tables / Columns

- `tenants`: `ix_tenants_slug` (unique), `ix_tenants_is_active`
- `user_tenant_memberships`: `ix_user_tenant_memberships_user_id`, `ix_user_tenant_memberships_tenant_id`, `ix_membership_user_status`
- `threat_events`: `ix_threat_events_tenant_id`
- `incidents`: `ix_incidents_tenant_id`
- `incident_notes`: `ix_incident_notes_tenant_id`
- `soar_actions`: `ix_soar_actions_tenant_id`

## Note on Scoped-Table Foreign Keys

`threat_events`, `incidents`, `incident_notes`, and `soar_actions` all report `fks=[]` after applying `007_phase43_multi_tenant`. `user_tenant_memberships` reports the expected `FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT`.
