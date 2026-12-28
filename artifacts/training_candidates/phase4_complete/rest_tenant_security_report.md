# Phase 4 — REST Tenant Security Report

Mounted `backend/app/api/tenant.py` at `/api/tenants` in `backend/app/main.py`:

| Endpoint | Enforcement |
|---|---|
| `GET /api/tenants/me/memberships` | Requires authenticated user (`401` if missing); returns only active memberships in active tenants |
| `GET /api/tenants/{tenant_id}/incidents` | Active membership + `view_incidents` + `search_incidents(tenant_id=ctx.tenant_id)` |
| `GET /api/tenants/{tenant_id}/incidents/{incident_id}` | Active membership + `view_incidents` + `TenantScopedRepository.get_scoped_by_attr` (`404` on cross-tenant/legacy `NULL` — IDOR safe) |
| `POST /api/tenants/{tenant_id}/incidents/{incident_id}/notes` | Active membership + `update_incidents` + `IncidentManager.add_note(..., tenant_id=ctx.tenant_id)` (`403` on cross-tenant/viewer) + audit |
| `GET /api/tenants/{tenant_id}/events` | Active membership + `view_evidence` + `TenantScopedRepository.list_scoped` |
| `GET /api/tenants/{tenant_id}/soar/actions` | Active membership + `view_incidents` + `TenantScopedRepository.list_scoped` |
| `POST /api/tenants/{tenant_id}/incidents/{incident_id}/soar/actions` | Active membership + `update_incidents` + `SOARService.create_action(..., tenant_ctx=ctx)` |
| `GET /api/tenants/{tenant_id}/audit` | Active membership + `export_reports` + filters `metadata["tenant_id"] == ctx.tenant_id` + redacts secrets |

Conflicting path `tenant_id` and `X-Tenant-ID` headers are rejected with HTTP `403` and logged as `TENANT_ACCESS_DENIED`. Legacy routes (`/api/incidents`, etc.) remain backward-compatible during cutover.
