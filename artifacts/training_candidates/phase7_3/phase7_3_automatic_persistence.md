# Phase 7.3 — Automatic Persistence

- **File Modified:** `backend/app/inference_engine.py`
- When a trusted `tenant_id` is present in `audit_metadata`, `analyze_event()` persists every canonical evidence item from `agent_fusion["canonical_evidence"]` via `EvidenceService(db).persist(ev, tenant_id=trusted_tenant_id, incident_id=incident_info["incident_id"])`, records `CANONICAL_EVIDENCE_PERSISTED` via `TenantAwareAuditService`, and returns `persisted_evidence_ids`.
- **Finding Noted:** `TenantAwareAuditService.record_event(..., db=db)` calls `db.commit()` internally; callers requiring full rollback across evidence + audit should commit evidence before calling `record_event()`.
