# CyberAI — Phase 4.3 Database Schema & Migration

- **Updated:** `backend/app/db/models.py` (`Tenant`, `UserTenantMembership`, nullable `tenant_id` FKs on 4 customer tables).
- **New Migration:** `backend/alembic/versions/007_phase43_multi_tenant.py` (`down_revision = '006_phase5_search'`).
  - Idempotent SQLite/PostgreSQL checks (`_table_exists`, `_column_exists`).
  - Fully reversible `downgrade()`.
  - **Not executed against any existing/production DB** (per strict Phase 4.3 rule).
- **Unique Constraint:** `uq_user_tenant_membership` on `(user_id, tenant_id)` verified via `IntegrityError` test.
