# Phase 4.3.1.2 — PostgreSQL Migration Compatibility Audit (`001`–`008`)

## Chain Summary

| Revision | Table/Column Ops | PostgreSQL Compatibility | Notes |
|---|---|---|---|
| `001_initial` | Creates 6 core tables & indexes | Compatible (online) | Uses `server_default='1'`/`'0'` on `sa.Boolean()` (`user_preferences`, `user_sessions`); valid PostgreSQL literal input, though `sa.true()`/`sa.false()` is cleaner. Unused `from sqlalchemy.dialects import sqlite` import. |
| `002_phase3d2` | Adds `incident_id`/`fingerprint`, creates `incidents` & `incident_notes` | Compatible (online) | Standard SQLAlchemy types and indexes. Unused `from sqlalchemy.dialects import sqlite` import. |
| `003_phase3d4` | Adds `incidents.attack_chain` (`JSON`) | Compatible (online) | Maps to PostgreSQL `JSON`. |
| `004_phase5_mitre` | Adds `incidents.attack_techniques` (`JSON`) | Compatible (online) | Maps to PostgreSQL `JSON`. |
| `005_phase5_soar` | Creates `soar_actions` table & indexes | Compatible (online) | `server_default='0'`/`'1'` on booleans (`dry_run`, `requires_confirmation`); valid PostgreSQL literal input. |
| `006_phase5_search` | Adds 3 search indexes | Compatible (online) | `index_exists()` fix from Phase 4.3.1 uses `{idx["name"] for idx in inspector.get_indexes(...)}`, portable to PostgreSQL. |
| `007_phase43_multi_tenant` | Creates `tenants`, `user_tenant_memberships`, nullable `tenant_id` columns & indexes | Compatible (online) | Uses `sa.true()`, `SERIAL`, `UNIQUE`, `FOREIGN KEY ... ON DELETE RESTRICT`. |
| `008_phase43_tenant_fks` | Adds 4 named FKs (`fk_{table}_tenant_id_tenants`) with `ON DELETE RESTRICT` | Compatible (online) | `op.batch_alter_table()` emits clean `ALTER TABLE ... ADD CONSTRAINT ...` / `DROP CONSTRAINT ...` on PostgreSQL. |

## Concrete Finding: Offline Mode (`alembic upgrade head --sql`)

Running `command.upgrade(cfg, "head", sql=True)` against `postgresql+psycopg://` fails immediately at `001_initial`:

```
NoInspectionAvailable: No inspection system is available for object of type <class 'sqlalchemy.engine.mock.MockConnection'>
```

**Cause:** Every migration (`001`–`008`) calls `sa.inspect(op.get_bind())` inside `upgrade()`/`downgrade()` for idempotency checks. In online mode against a real PostgreSQL connection this works; in offline `--sql` generation mode, Alembic supplies a `MockConnection` that does not support inspection.

**Impact:** Does not break `docker-compose.yml` (`alembic upgrade head` runs online). Offline SQL export is blocked unless guarded by `if not context.is_offline_mode():` in future migrations.

## Compiled PostgreSQL DDL for `007` and `008`

Using `sa.create_mock_engine("postgresql+psycopg://", ...)` with a mock `Inspector`:

### `008_phase43_tenant_fks.upgrade()`
```sql
ALTER TABLE threat_events ADD CONSTRAINT fk_threat_events_tenant_id_tenants FOREIGN KEY(tenant_id) REFERENCES tenants (id) ON DELETE RESTRICT;
ALTER TABLE incidents ADD CONSTRAINT fk_incidents_tenant_id_tenants FOREIGN KEY(tenant_id) REFERENCES tenants (id) ON DELETE RESTRICT;
ALTER TABLE incident_notes ADD CONSTRAINT fk_incident_notes_tenant_id_tenants FOREIGN KEY(tenant_id) REFERENCES tenants (id) ON DELETE RESTRICT;
ALTER TABLE soar_actions ADD CONSTRAINT fk_soar_actions_tenant_id_tenants FOREIGN KEY(tenant_id) REFERENCES tenants (id) ON DELETE RESTRICT;
```

### `008_phase43_tenant_fks.downgrade()`
```sql
ALTER TABLE threat_events DROP CONSTRAINT fk_threat_events_tenant_id_tenants;
ALTER TABLE incidents DROP CONSTRAINT fk_incidents_tenant_id_tenants;
ALTER TABLE incident_notes DROP CONSTRAINT fk_incident_notes_tenant_id_tenants;
ALTER TABLE soar_actions DROP CONSTRAINT fk_soar_actions_tenant_id_tenants;
```

All emitted DDL is valid standard PostgreSQL syntax. Note: `007` and `008` were preserved unchanged (no demonstrable online PostgreSQL incompatibility found).
