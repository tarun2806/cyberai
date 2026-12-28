# Phase 7.3 — Architecture Integration

End-to-end connected flow:
`Detection → InferenceEngine.analyze_event() → SOCAgent.analyze_full_spectrum() → CanonicalEvidence → EvidenceService.persist() → canonical_evidence (migration 009) → TenantAwareAuditService → ConnectionManager.publish_evidence_created() → /api/tenants/{tenant_id}/evidence → IncidentEvidence.tsx`
