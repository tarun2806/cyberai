# Phase 7.2 — Database Design

- **Model:** `CanonicalEvidenceRecord` in `backend/app/db/models.py` (`__tablename__ = "canonical_evidence"`)
- **Primary Key:** `id` (UUID string matching `CanonicalEvidence.evidence_id`)
- **Tenant Isolation:** `tenant_id` (`ForeignKey("tenants.id", ondelete="RESTRICT")`, `nullable=False`, indexed)
- **Indexes:** Single-column indexes on `id`, `tenant_id`, `incident_id`, `source_module`, `analysis_status`, `entity_reference`, `severity`, `observed_at`, `created_at` + composite indexes `ix_canonical_evidence_tenant_observed`, `ix_canonical_evidence_tenant_incident`, `ix_canonical_evidence_tenant_module`.
