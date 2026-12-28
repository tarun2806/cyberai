# Phase 4.3.1 — Legacy Data Preservation & Ownership Safety Report

## 1. Existing Dev Databases (Read-Only Check)

Neither database was migrated or modified:

| Path | `alembic_version` | Tables | Key Row Counts |
|---|---|---|---|
| `./backend/data/cyberai.db` | `006_phase5_search` | 10 | `threat_events=80`, `incidents=14`, `incident_notes=0`, `soar_actions=0` |
| `./data/cyberai.db` | `None` (no `alembic_version` table) | 11 | `threat_events=42`, `incidents=8`, `incident_notes=0`, `soar_actions=0`, `tenants=0`, `user_tenant_memberships=0` |

## 2. Legacy Preservation Verified on Disposable SQLite

After inserting 1 row each into `threat_events`, `incidents`, `incident_notes`, and `soar_actions` at revision `006_phase5_search`:
- After upgrade `006 -> 007`: all 4 rows preserved with `tenant_id IS NULL` (`non_null_tenant_id = 0`).
- After downgrade `007 -> 006` and re-upgrade `006 -> 007`: all 4 rows still preserved with `tenant_id IS NULL` (`non_null_tenant_id = 0`).

## 3. Ownership Safety Checks

- **No fake default tenant:** `007_phase43_multi_tenant.py` inserts no tenant rows and sets no default value on `tenant_id`.
- **Legacy NULL records stay unassigned:** Unresolved legacy records remain `tenant_id = NULL` until ownership is established through an explicit backfill process.
- **No implicit NULL exposure in tenant context helper:** `backend/app/security/tenant_context.py` requires an explicit active membership; `test_tenant_scoped_query_excludes_other_tenant_and_legacy_null` and `test_assert_same_tenant_blocks_cross_tenant_and_null` both pass.
- **Membership constraints verified:** Duplicate `(user_id, tenant_id)` and invalid `user_tenant_memberships.tenant_id` are rejected at the database level under `PRAGMA foreign_keys = ON`.
- **Remaining gap:** DB-level FK enforcement for `tenant_id` on `threat_events`, `incidents`, `incident_notes`, and `soar_actions` is not yet created by migration `007` (see `migration_chain_audit.md`).
