# Phase 7.2 — Correlation Integration

- `EvidenceService.attach_to_incident(evidence_id, incident_id, tenant_id)` enforces that both the evidence record and target `Incident` belong to the same `tenant_id`.
- Cross-tenant association raises `PermissionError` (`test_evidence_service_rejects_cross_tenant_incident_link` **PASSED**).
