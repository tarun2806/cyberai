# Phase 4 — Database and Tenant Integrity

- **Alembic head:** `008_phase43_tenant_fks` (single linear chain `001`–`008`).
- **Models:** Exact 11-table and foreign-key parity verified between `Base.metadata` (`backend/app/db/models.py`) and migrated schema (`backend/alembic/env.py` imports all 11 models).
- **Scoped tables with `FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT`:**
  1. `threat_events` (`fk_threat_events_tenant_id_tenants`)
  2. `incidents` (`fk_incidents_tenant_id_tenants`)
  3. `incident_notes` (`fk_incident_notes_tenant_id_tenants`)
  4. `soar_actions` (`fk_soar_actions_tenant_id_tenants`)
- **Membership constraints:** `uq_user_tenant_membership` on `(user_id, tenant_id)` and `tenant_id -> tenants(id) ON DELETE RESTRICT`.
- **Legacy data safety:** `tenant_id` remains nullable; unresolved legacy rows remain `NULL` and are excluded from all tenant-scoped queries. Existing dev DBs (`./backend/data/cyberai.db`, `./data/cyberai.db`) were untouched.
