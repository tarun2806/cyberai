# Phase 6.1 — Tenant API Migration Matrix

| Frontend Route | Current Client Call | Tenant Header | Backend Enforcement | Status |
|---|---|---|---|---|
| `/dashboard/workspace` | `api.getTenantIncidents`, `getTenantEvents`, `getTenantSOARActions`, `getTenantAuditLogs` | `X-Tenant-ID` + path `tenant_id` | Strict (`/api/tenants/{tid}/...`) | **Migrated & Verified** |
| `/dashboard/incidents` | `api.getIncidents` → `/api/incidents` | `X-Tenant-ID` auto-attached | Legacy RBAC; backend `/api/tenants/{tid}/incidents` available | **Follow-up cutover** |
| `/dashboard/incidents/[incidentId]` | `api.getIncident`, `api.getIncidentNotes` | `X-Tenant-ID` auto-attached | Legacy RBAC; backend `/api/tenants/{tid}/incidents/{id}` available | **Follow-up cutover** |
| `/dashboard/logs` | `api.get('/api/history?limit=100')` | `X-Tenant-ID` auto-attached | Legacy RBAC; dedicated `/api/tenants/{tid}/events` available | **Follow-up cutover** |
| `/dashboard/phishing` | `lib/api.ts` | `X-Tenant-ID` auto-attached | Fail-closed backend (Phase 4.1.2) | **Preserved** |
| `/dashboard/malware` | `lib/api.ts` | `X-Tenant-ID` auto-attached | Fail-closed backend (Phase 4.1.2) | **Preserved** |
| `/dashboard/network` | `lib/api.ts` | `X-Tenant-ID` auto-attached | Strict 78-feature validator + HTTP 422 | **Preserved** |
| `/dashboard/ai-autopilot` | `lib/api.ts` | `X-Tenant-ID` auto-attached | SOAR RBAC + tenant checks on `/api/tenants/...` | **Preserved** |
| `/dashboard/settings`, `/dashboard/admin` | `lib/api.ts` | `X-Tenant-ID` auto-attached | Fail-closed `AuthGuard` + backend RBAC | **Preserved** |
