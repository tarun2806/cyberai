# Phase 4 — Architecture and Design

## Centralized Multi-Tenant Security Layer

All tenant identity, membership verification, authorization, scoping, and sanitized audit logging live in one module: `backend/app/security/tenant_context.py`.

| Component | Responsibility |
|---|---|
| `TenantContext` | Immutable server-verified `(tenant_id, user_id, role, tenant_type)` |
| `resolve_tenant_context()` | Verifies authenticated user + active `Tenant` + active `UserTenantMembership` |
| `TenantMembershipService` | `create_tenant`, `add_member`, `revoke_member`, `list_user_memberships` |
| `TenantAuthorizationService` | `require_access`, `resolve_from_request` (rejects conflicting path vs `X-Tenant-ID`) |
| `TenantScopedRepository` | Generic `list_scoped`, `get_scoped_by_attr` (excludes other tenants and `NULL` legacy rows) |
| `TenantAwareAuditService` | Redacts secrets (`password`, `token`, `api_key`, `secret`, `authorization`, etc.) and tags `tenant_id` |

## Cross-Layer Integration

- **Database:** `tenants`, `user_tenant_memberships`, nullable `tenant_id` FK (`ON DELETE RESTRICT`) on `threat_events`, `incidents`, `incident_notes`, `soar_actions` (migrations `007` & `008`).
- **REST:** `/api/tenants/...` (`backend/app/api/tenant.py`, mounted in `backend/app/main.py`).
- **WebSocket:** `ConnectionManager.tenant_rooms` + `join_tenant_room()` + tenant-scoped Redis Pub/Sub envelopes + `get_ws_authenticated_tenant_user()`.
- **Correlation & Search:** `IncidentManager.process_event()` / `_find_matching_incident()` / `_create_incident()` / `add_note()` and `search_incidents(tenant_id=...)`.
- **SOAR:** `SOARService.get_available_playbooks()` / `create_action()` enforce `tenant_ctx`, inherit `tenant_id`, scope idempotency keys, and audit cross-tenant denials.
