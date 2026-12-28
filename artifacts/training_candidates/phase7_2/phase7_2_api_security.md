# Phase 7.2 — Tenant-Scoped API Security

- **Router:** `backend/app/api/evidence.py`, mounted under `/api/tenants` in `backend/app/main.py`:
  - `GET /api/tenants/{tenant_id}/evidence`
  - `GET /api/tenants/{tenant_id}/evidence/summary`
  - `GET /api/tenants/{tenant_id}/evidence/incident/{incident_id}`
  - `GET /api/tenants/{tenant_id}/evidence/{evidence_id}`
- **Auth & Isolation:** Enforced via `TenantAuthorizationService.resolve_from_request()`. Cross-tenant list returns `403`; cross-tenant record lookup returns `404`.
- **Test Verified:** `test_evidence_api_tenant_isolation_and_idor` **PASSED**.
