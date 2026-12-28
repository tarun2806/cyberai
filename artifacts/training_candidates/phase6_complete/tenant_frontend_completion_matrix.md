# Phase 6 — Tenant Frontend Completion Matrix

| Frontend Route | Nav Link | API Client Usage | Tenant Isolation Status |
|---|---|---|---|
| `/dashboard` | Yes (Dashboard) | `lib/api.ts` | AuthGuard fail-closed; Workspace switcher in TopBar |
| `/dashboard/workspace` | **Added** (`Sidebar.tsx`) | `api.getTenantIncidents`, `getTenantEvents`, `getTenantSOARActions`, `getTenantAuditLogs` | **Fully tenant-scoped** (`/api/tenants/{tenant_id}/...`) |
| `/dashboard/incidents` | **Added** (`Sidebar.tsx`, nested active state) | `api.getIncidents` (sends `X-Tenant-ID` automatically) | Legacy endpoint; backend `/api/tenants/{tid}/incidents` ready for full cutover |
| `/dashboard/incidents/[incidentId]` | Nested under `/dashboard/incidents` | `api.getIncident`, `api.getIncidentNotes` (sends `X-Tenant-ID`) | Legacy endpoint; backend `/api/tenants/{tid}/incidents/{id}` ready |
| `/dashboard/logs` | Yes (Logs & Activity) | `api.get('/api/history?limit=100')` (sends `X-Tenant-ID`) | Legacy endpoint; RBAC-gated |
| `/dashboard/phishing` | Yes | `lib/api.ts` | Fail-closed backend (Phase 4.1.2); model blockers documented (Phase 3.3) |
| `/dashboard/malware` | Yes | `lib/api.ts` | Fail-closed backend (Phase 4.1.2) |
| `/dashboard/network` | Yes | `lib/api.ts` | Strict 78-feature validator + HTTP 422 UI (Phase 3.5.4) |
| `/dashboard/ai-autopilot` | Yes | `lib/api.ts` | SOAR confirmation & tenant isolation enforced server-side |
| `/dashboard/settings` | Yes | `lib/api.ts` | Protected by fail-closed `AuthGuard` |
| `/dashboard/admin` | Direct route | `lib/api.ts` | Protected by fail-closed `AuthGuard` + backend RBAC |
