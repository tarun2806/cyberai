# CyberAI — Phase 4.3 Tenant Context Implementation

- **New:** `backend/app/security/tenant_context.py`
- Provides:
  - `resolve_tenant_context(db, user, requested_tenant_id)` — enforces auth (`401`), valid `tenant_id` (`403`), active `Tenant` (`403`), and active `UserTenantMembership` (`403`).
  - `scope_query_to_tenant(query, model, ctx)` — filters `model.tenant_id == ctx.tenant_id` (excludes `NULL` legacy rows & other tenants).
  - `assert_same_tenant(record_tenant_id, ctx)` — denies `None` and cross-tenant references.
  - `bind_evidence_tenant(evidence, ctx)` — stamps server-verified `ctx.tenant_id` onto `CanonicalEvidence`.
