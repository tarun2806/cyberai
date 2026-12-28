# Phase 8 — SOC Evidence Lifecycle

- **Classification:** `PASS`
- `CanonicalEvidence` (`v1.0`) → `EvidenceService.persist()` → `canonical_evidence` table (migration `009`) → `/api/tenants/{tenant_id}/evidence/*` → `IncidentEvidence.tsx` + `ConnectionManager.publish_evidence_created()`.
- Missing `auth`/`http` telemetry remains `INSUFFICIENT_EVIDENCE` (`None`); `RiskEngine` excludes omitted keys instead of substituting `0.0`.
