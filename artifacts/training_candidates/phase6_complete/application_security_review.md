# Phase 6 — Application Security Review

**Scope note:** Focused static inspection + automated backend/frontend security tests (not a full external penetration test).

## Verified Controls

- **Production auth bypass removed:** Zero `auth-bypass-token`, `admin-default`, or `const isAdmin = true` occurrences remain in `frontend/`.
- **Fail-closed route guard:** `AuthGuard` blocks rendering and redirects unauthenticated users to `/login`.
- **Server-side tenant authority:** Every `/api/tenants/...` endpoint verifies Firebase identity, active membership, RBAC permission, and `tenant_id` ownership independently of frontend state.
- **IDOR & legacy `NULL` isolation:** Cross-tenant and `NULL`-tenant incident reads return `404`; writes return `403`.
- **WebSocket isolation:** `ConnectionManager.tenant_rooms` + `join_tenant_room()` + client `tenantEpoch` teardown + `tenant_id` frame filter.
- **SOAR safety:** Preserves analyst/admin RBAC, confirmation tokens, dry-run simulation, tenant-scoped idempotency keys, and `SOAR_CROSS_TENANT_DENIED` audit logging.
- **Audit secret redaction:** `TenantAwareAuditService` recursively redacts `password`, `token`, `secret`, `api_key`, `authorization`, etc.
- **Database FK integrity:** Verified on both SQLite and live PostgreSQL 16.16 (GitHub Actions run `52247363171`).
