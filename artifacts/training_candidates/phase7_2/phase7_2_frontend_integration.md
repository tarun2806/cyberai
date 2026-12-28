# Phase 7.2 — Frontend Integration

- Added tenant-scoped client methods in `frontend/lib/api.ts`:
  - `getTenantEvidence(tenantId, params)`
  - `getTenantEvidenceSummary(tenantId)`
  - `getIncidentCanonicalEvidence(tenantId, incidentId)`
  - `getTenantEvidenceById(tenantId, evidenceId)`
- Visual canonical-evidence panel inside `IncidentEvidence.tsx` remains **NOT_IMPLEMENTED** in this pass (existing `ThreatEvent` view untouched).
