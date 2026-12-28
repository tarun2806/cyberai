# Incident IDOR Remediation Verification
- **Classification:** **`PASS`**
- `_enforce_incident_tenant()` applied to **both** `GET /api/incidents/{incident_id}` and `GET /api/incidents/{incident_id}/events` in `backend/app/api/incident.py`.
- Verified by `backend/tests/test_incident_idor_fix.py` (same-tenant `200`, cross-tenant `403` with zero IP leakage, missing `404`, legacy `tenant_id=None` `200`) and live Redis Playwright test `18`.
