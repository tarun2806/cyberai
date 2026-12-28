# Phase 6.3 — Tenant API Security Final Verification

## Frontend Pages Cut Over to Explicit Tenant-Scoped Routes

1. **`frontend/app/dashboard/workspace/page.tsx`:** `/api/tenants/{tid}/incidents`, `/events`, `/soar/actions`, `/audit`.
2. **`frontend/app/dashboard/incidents/page.tsx`:** **Migrated in Phase 6.3** from legacy `/api/incidents` to `api.getTenantIncidents(activeTenant.tenant_id, params)` (`/api/tenants/{tid}/incidents`). Clears stale state on `tenantEpoch` switch.
3. **`frontend/app/dashboard/logs/page.tsx`:** **Migrated in Phase 6.3** from legacy `/api/history` to `api.getTenantEvents(activeTenant.tenant_id, 100, 0)` (`/api/tenants/{tid}/events`). Clears stale state on `tenantEpoch` switch and uses a `cancelled` race-condition guard.

## Backend Enforcement Verified

- Every `/api/tenants/...` route resolves active membership via `TenantAuthorizationService.resolve_from_request()`, rejects conflicting `X-Tenant-ID` headers (`403`), enforces RBAC permissions, and scopes ORM queries strictly to `ctx.tenant_id` (excluding other tenants and `NULL` legacy rows).
