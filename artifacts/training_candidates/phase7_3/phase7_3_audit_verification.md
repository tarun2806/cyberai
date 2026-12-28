# Phase 7.3 — Audit Verification

- Evidence persistence emits `CANONICAL_EVIDENCE_PERSISTED` via `TenantAwareAuditService.record_event()` referencing `evidence:{id}`, `incident_id`, `source_module`, and `analysis_status` (no raw sensitive payloads).
- Access denials on `/api/tenants/{tenant_id}/evidence*` record `TENANT_ACCESS_DENIED`.
- Existing hash-chain integrity preserved.
