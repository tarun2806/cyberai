# Phase 6.2 — Tenant API Final Migration Matrix

| Frontend Route | API Method & Path | Tenant Source | Backend Enforcement | Status |
|---|---|---|---|---|
| `/dashboard/workspace` | `api.getTenantIncidents`, `getTenantEvents`, `getTenantSOARActions`, `getTenantAuditLogs` | Path `tenant_id` + `X-Tenant-ID` | Strict (`/api/tenants/{tid}/...`, active membership + RBAC) | **Migrated & Verified** |
| `/dashboard/incidents` | `api.getIncidents` → `/api/incidents` | Auto `X-Tenant-ID` | Legacy RBAC; `/api/tenants/{tid}/incidents` available | **Pending UI cutover** |
| `/dashboard/incidents/[incidentId]` | `api.getIncident`, `api.getIncidentNotes` | Auto `X-Tenant-ID` | Legacy RBAC; `/api/tenants/{tid}/incidents/{id}` available | **Pending UI cutover** |
| `/dashboard/logs` | `api.get('/api/history?limit=100')` | Auto `X-Tenant-ID` | Legacy RBAC; `/api/tenants/{tid}/events` available | **Pending UI cutover** |
| `/dashboard/phishing`, `/malware`, `/network` | `lib/api.ts` | Auto `X-Tenant-ID` | Fail-closed detectors + HTTP 422 validation | **Preserved** |
| `/dashboard/ai-autopilot` | `lib/api.ts` | Auto `X-Tenant-ID` | SOAR RBAC + tenant checks on `/api/tenants/...` | **Preserved** |
| `/dashboard/settings`, `/dashboard/admin` | `lib/api.ts` | Auto `X-Tenant-ID` | Fail-closed `AuthGuard` + backend RBAC | **Preserved** |
