# Phase 7.2 — Architecture Assessment

- **Before Phase 7.2:** No `canonical_evidence` table existed; `SOCAgent` emitted `canonical_evidence` JSON in-memory only; `ThreatEvent` stored `model_versions_used` JSON; `IncidentEvidence.tsx` rendered legacy `ThreatEvent` rows.
- **After Phase 7.2:**
  `CanonicalEvidence (Pydantic v2) → EvidenceService → CanonicalEvidenceRecord (canonical_evidence table, migration 009) → Tenant-Scoped REST API (/api/tenants/{tenant_id}/evidence/*) → frontend/lib/api.ts`
