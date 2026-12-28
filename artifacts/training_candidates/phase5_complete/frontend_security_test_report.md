# Phase 5 — Frontend Security Test Report

- **Server-side authority:** Frontend `TenantContext` and `localStorage` (`cyberai_active_tenant_id`) are UX state only. Every protected backend endpoint independently validates Firebase token, active `UserTenantMembership`, RBAC permission, and `tenant_id` ownership (`test_phase4_complete_security.py`, `7/7 passed`; `test_phase43_multi_tenant.py`, `14/14 passed`).
- **Stale cache prevention:** `switchTenant()` increments `tenantEpoch`, which clears `/dashboard/workspace` state, closes the old WebSocket (`1000, 'tenant_switch'`), and clears `stream`/`lastEvent`/`lastIncidentEvent`/`seenEventIdsRef`.
- **Defense-in-depth WS filtering:** `SocketContext` drops any frame with a mismatched `tenant_id`.
- **Error handling:** `ApiError` handles `401`, `403`, `404` (non-leaking), `422`, `429`, timeout (`408`), offline (`0`), and `5xx` consistently.
- **Outstanding security item documented:** `frontend/contexts/AuthContext.tsx` retains a pre-existing `localStorage` `'auth-bypass-token'` / `isAdmin = true` demo fallback that must be removed before production deployment.
