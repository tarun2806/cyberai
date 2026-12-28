# Phase 4.3.1.3 — Alembic Offline Mode Analysis

## Investigation

`grep -rn "sa\.inspect(" backend/alembic/versions/` identified **14 call sites across all 8 migrations**:

- `001_initial_schema.py`: line 23
- `002_phase3d2_incident_management.py`: lines 32, 38, 45
- `003_phase3d4_attack_chain.py`: lines 27, 33
- `004_phase5_mitre.py`: lines 27, 33
- `005_phase5_soar.py`: line 27
- `006_phase5_search.py`: line 33
- `007_phase43_multi_tenant.py`: lines 27, 31
- `008_phase43_tenant_fks.py`: lines 32, 43, 65

## Root Cause

In Alembic offline mode (`alembic upgrade head --sql`), `op.get_bind()` returns a `sqlalchemy.engine.mock.MockConnection`, which raises `NoInspectionAvailable` when passed to `sa.inspect()`.

## Architectural Decision

**Do NOT rewrite historical migrations `001`–`008`.**

- Rationale:
  1. The platform deployment path (`docker-compose.yml` `migration` service) executes `alembic upgrade head` **online**, where `sa.inspect(bind)` works reliably across SQLite and PostgreSQL.
  2. Fixing offline `--sql` mode would require modifying all 8 migrations including 7 historical revisions, creating unnecessary regression risk for zero online-deployment benefit.
  3. **Policy going forward:** Offline `--sql` generation is documented as unsupported for `001`–`008`; if offline SQL export becomes a deployment requirement in the future, add `context.is_offline_mode()` guards starting with new migrations (or in a dedicated migration-tooling task).
