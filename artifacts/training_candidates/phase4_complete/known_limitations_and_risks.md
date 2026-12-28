# Phase 4 — Known Limitations and Risks

1. **Legacy route cutover:** `/api/tenants/...` enforces strict tenant isolation; legacy `/api/incidents/...` routes remain backward-compatible until frontend callers send `X-Tenant-ID` or migrate to `/api/tenants/...`.
2. **Audit log table tenant column:** `audit_logs` stores `tenant_id` inside `metadata` JSON (preserving `001`–`008` immutability). Adding a dedicated indexed `audit_logs.tenant_id` column in a future migration `009` is recommended for high-volume audit queries.
3. **Offline Alembic `--sql` mode:** Unsupported across `001`–`008` due to 14 `sa.inspect(op.get_bind())` calls; online `alembic upgrade head` is verified on both SQLite and PostgreSQL 16.
4. **SQLite FK PRAGMA:** SQLite requires `PRAGMA foreign_keys = ON` per connection; PostgreSQL enforces FKs unconditionally.
5. **Pre-existing warnings:** `1,316+` `datetime.utcnow()` deprecations and `20` Pydantic v2 `Field(env=...)` warnings remain across legacy modules.
6. **Branch state:** `ci/pg16-migration-check` has **not** been merged into `main`; Phase 4 application code changes remain uncommitted on `main` pending explicit release approval.
