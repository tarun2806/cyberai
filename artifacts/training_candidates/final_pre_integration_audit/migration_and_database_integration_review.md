# Migration & Database Integration Review

- **Chain:** Linear `001_initial` → `008_phase43_tenant_fks` (single head).
- **Foreign keys:** `fk_{table}_tenant_id_tenants` (`ON DELETE RESTRICT`) on `threat_events`, `incidents`, `incident_notes`, `soar_actions`; nullable `tenant_id` preserves legacy `NULL` records.
- **No destructive ops:** Zero `DROP` data-loss changes on upgrade; `008` downgrade cleanly removes FKs while keeping rows intact.
- **Alembic metadata:** `backend/alembic/env.py` imports all 11 SQLAlchemy models.
- **Migration 009:** Deferred — `audit_logs.tenant_id` is inside SHA-256 hash-chained `metadata` JSON (tamper test verified).
- **PostgreSQL 16 CI:** Run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) passed on `632d609` (`001`–`008` + `models.py` unchanged since `632d609`). Must re-run on the integration PR.
