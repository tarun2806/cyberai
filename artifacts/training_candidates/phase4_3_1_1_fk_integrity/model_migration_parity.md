# Phase 4.3.1.1 — Model / Migration Parity Report

Compared SQLAlchemy `Base.metadata` against a freshly migrated SQLite database at revision `008_phase43_tenant_fks`.

## Table Parity

Exact match on all 11 application tables (`alembic_version` excluded):
`attack_chains`, `audit_logs`, `decision_outcomes`, `incident_notes`, `incidents`, `soar_actions`, `tenants`, `threat_events`, `user_preferences`, `user_sessions`, `user_tenant_memberships`.

## Foreign-Key Parity (100% Exact Match)

| Table | Model FK | Migrated DB FK | `ondelete` | Status |
|---|---|---|---|---|
| `attack_chains` | none | none | — | MATCH |
| `audit_logs` | none | none | — | MATCH |
| `decision_outcomes` | `event_id -> threat_events.id` | `event_id -> threat_events.id` | `None` | MATCH |
| `incident_notes` | `tenant_id -> tenants.id` | `tenant_id -> tenants.id` | `RESTRICT` | MATCH |
| `incidents` | `tenant_id -> tenants.id` | `tenant_id -> tenants.id` | `RESTRICT` | MATCH |
| `soar_actions` | `tenant_id -> tenants.id` | `tenant_id -> tenants.id` | `RESTRICT` | MATCH |
| `tenants` | none | none | — | MATCH |
| `threat_events` | `tenant_id -> tenants.id` | `tenant_id -> tenants.id` | `RESTRICT` | MATCH |
| `user_preferences` | none | none | — | MATCH |
| `user_sessions` | none | none | — | MATCH |
| `user_tenant_memberships` | `tenant_id -> tenants.id` | `tenant_id -> tenants.id` | `RESTRICT` | MATCH |

## Documented Pre-Existing Non-FK Discrepancies (Out of Phase 4.3.1.1 Scope)

| Table | Type | Details |
|---|---|---|
| `tenants` | Model-only indexes | `ix_tenants_created_at`, `ix_tenants_id` (unique `slug` constraint matches) |
| `user_tenant_memberships` | Model-only indexes | `ix_user_tenant_memberships_created_at`, `ix_user_tenant_memberships_id`, `ix_user_tenant_memberships_status` (`uq_user_tenant_membership` matches) |
| `threat_events` | DB-only index | `ix_threat_events_destination_ip` (added by `006_phase5_search`) |
| `incidents` | DB-only indexes / nullability | `ix_incidents_created_id`, `ix_incidents_primary_threat_type` (from `006_phase5_search`); `incident_id` is `NOT NULL` in DB, `nullable=True` default in model |
| `soar_actions` | Model-only indexes / nullability | `ix_soar_actions_action_type`, `ix_soar_actions_id`; 9 columns are `NOT NULL` in DB (`005_phase5_soar`) vs `nullable=True` default in model; unique `action_id` and `idempotency_key` match |

No tenant `tenant_id` nullability differences exist across any table (`col_null_diffs={}` for `tenants`, `user_tenant_memberships`, `threat_events`, `incident_notes`, and all `tenant_id` columns).
