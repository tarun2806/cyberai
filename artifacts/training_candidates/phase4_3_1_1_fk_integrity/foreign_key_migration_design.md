# Phase 4.3.1.1 — Foreign-Key Migration Design

## Strategy

Created a new additive Alembic migration rather than rewriting `007_phase43_multi_tenant.py`:

- **File:** `backend/alembic/versions/008_phase43_tenant_fks.py`
- **Revision:** `008_phase43_tenant_fks`
- **Down revision:** `007_phase43_multi_tenant`

## Constraints Added

Using `op.batch_alter_table(tbl)` (required for SQLite table rebuild support and portable to PostgreSQL):

| Table | Constraint Name | Column | Referenced Target | On Delete | Nullability |
|---|---|---|---|---|---|
| `threat_events` | `fk_threat_events_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` | `NULL` allowed |
| `incidents` | `fk_incidents_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` | `NULL` allowed |
| `incident_notes` | `fk_incident_notes_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` | `NULL` allowed |
| `soar_actions` | `fk_soar_actions_tenant_id_tenants` | `tenant_id` | `tenants.id` | `RESTRICT` | `NULL` allowed |

## Safety & Reversibility

- `upgrade()` verifies `tenants` exists and checks `sa.inspect(bind).get_foreign_keys(tbl)` before creating each FK (idempotent).
- `downgrade()` inspects matching `(constrained_columns=["tenant_id"], referred_table="tenants")` FKs and drops them via `batch_alter_table`.
- Preserves nullable `tenant_id` for unresolved legacy records; introduces no default tenant and performs no data reassignment.
- Does not touch `./backend/data/cyberai.db` or `./data/cyberai.db`.
