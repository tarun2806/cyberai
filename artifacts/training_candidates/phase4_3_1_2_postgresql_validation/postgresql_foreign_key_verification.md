# Phase 4.3.1.2 — PostgreSQL Foreign-Key Verification

## Status

**Live PostgreSQL catalog verification: NOT EXECUTED (blocked — no live PostgreSQL server in this environment).**

Do **not** treat DDL compilation as live execution proof.

## Expected Constraints (DDL-Verified via `postgresql+psycopg` Dialect)

| Table | Constraint Name | Column | Referenced Table.Column | `delete_rule` |
|---|---|---|---|---|
| `threat_events` | `fk_threat_events_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` |
| `incidents` | `fk_incidents_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` |
| `incident_notes` | `fk_incident_notes_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` |
| `soar_actions` | `fk_soar_actions_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` |
| `user_tenant_memberships` | *(PostgreSQL auto-named)* | `tenant_id` | `tenants.id` | `RESTRICT` |

## Automated Catalog Verification Query

`backend/tests/test_postgresql_tenant_migration.py` executes the exact `information_schema` join (plus `referential_constraints.delete_rule`) when `CYBERAI_PG_TEST_URL` is configured:

- Asserts all 4 scoped tables have a foreign key referencing `tenants(id)` with `delete_rule = 'RESTRICT'`.
- Asserts valid tenant-owned inserts succeed.
- Asserts invalid non-null `tenant_id` inserts raise `sqlalchemy.exc.IntegrityError` on all 4 tables.
- Asserts `DELETE FROM tenants WHERE id = 'pg-t1'` raises `sqlalchemy.exc.IntegrityError`.
- Asserts `downgrade 008 -> 007` removes all 4 FKs while keeping rows intact.
- Asserts `upgrade 007 -> 008` and repeated `upgrade head` restore all 4 FKs cleanly.
