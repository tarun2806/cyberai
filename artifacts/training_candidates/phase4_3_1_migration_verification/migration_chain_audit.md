# Phase 4.3.1 — Alembic Migration Chain Audit

## 1. Revision Chain Verification

Inspected all revisions under `backend/alembic/versions/`:

| Order | File | `revision` | `down_revision` | Purpose |
|---|---|---|---|---|
| 1 | `001_initial_schema.py` | `001_initial` | `None` | Initial CyberAI schema |
| 2 | `002_phase3d2_incident_management.py` | `002_phase3d2` | `001_initial` | Incident management tables/columns |
| 3 | `003_phase3d4_attack_chain.py` | `003_phase3d4` | `002_phase3d2` | Attack chain persistence |
| 4 | `004_phase5_mitre.py` | `004_phase5_mitre` | `003_phase3d4` | MITRE ATT&CK enrichment persistence |
| 5 | `005_phase5_soar.py` | `005_phase5_soar` | `004_phase5_mitre` | SOAR containment actions persistence |
| 6 | `006_phase5_search.py` | `006_phase5_search` | `005_phase5_soar` | Search supporting indexes |
| 7 | `007_phase43_multi_tenant.py` | `007_phase43_multi_tenant` | `006_phase5_search` | Multi-tenant foundation |

The revision chain is strictly linear with a single head (`007_phase43_multi_tenant`) and no branching or broken `down_revision` references.

## 2. Pre-existing Bug Found and Fixed in `006_phase5_search.py`

- **Location:** `backend/alembic/versions/006_phase5_search.py:31-35`
- **Root cause:** `index_exists(name)` checked `name in inspector.get_indexes('incidents') or name in inspector.get_indexes('threat_events')`. SQLAlchemy's `inspector.get_indexes()` returns `list[dict]`, not `list[str]`, so the membership check always evaluated to `False`.
- **Impact:** Fresh `001 -> 006` upgrades on SQLite crashed with `sqlite3.OperationalError: index ix_incidents_primary_threat_type already exists`, and `downgrade()` skipped dropping indexes.
- **Minimal fix applied:** Compare against `{idx["name"] for idx in inspector.get_indexes('incidents')} | {idx["name"] for idx in inspector.get_indexes('threat_events')}`.
- **Verification:** Fresh `001 -> 006 -> 007 -> 006 -> 007` cycle now succeeds on disposable SQLite.

## 3. Model-to-Migration Discrepancies Identified

1. **Missing FK constraints on scoped tables in `007_phase43_multi_tenant.py`:**
   - `backend/app/db/models.py` declares `ForeignKey("tenants.id", ondelete="RESTRICT")` on `threat_events.tenant_id`, `incidents.tenant_id`, `incident_notes.tenant_id`, and `soar_actions.tenant_id`.
   - `007_phase43_multi_tenant.py` adds these columns with `op.add_column(tbl, sa.Column("tenant_id", sa.String(), nullable=True))` **without** the foreign key constraint.
   - `user_tenant_memberships.tenant_id` **does** declare and enforce `ForeignKey("tenants.id", ondelete="RESTRICT")`.
   - Verified empirically on disposable SQLite with `PRAGMA foreign_keys = ON`: invalid `user_tenant_memberships.tenant_id` is rejected with `IntegrityError`, while invalid `incidents.tenant_id` is currently **not** rejected at the DB level.
   - **Recommended follow-up:** Add named FKs via `op.batch_alter_table()` (or a dedicated follow-up migration `008`) so SQLite and PostgreSQL enforce referential integrity on all 4 scoped tables.

2. **Incomplete model imports in `backend/alembic/env.py`:**
   - Line 16 imports only `ThreatEvent, UserPreference, AuditLog, UserSession, DecisionOutcome, AttackChain`.
   - Missing `Tenant`, `UserTenantMembership`, `Incident`, `IncidentNote`, `SOARAction` for autogenerate metadata (does not affect manual migrations).
   - Not modified in Phase 4.3.1 to keep scope minimal.

3. **Existing dev DB state (read-only inspection, untouched):**
   - `./backend/data/cyberai.db`: `alembic_version = [('006_phase5_search',)]`, 10 tables (`threat_events=80`, `incidents=14`, `incident_notes=0`, `soar_actions=0`).
   - `./data/cyberai.db`: `alembic_version = None`, 11 tables (`threat_events=42`, `incidents=8`, `incident_notes=0`, `soar_actions=0`, `tenants=0`, `user_tenant_memberships=0`).
