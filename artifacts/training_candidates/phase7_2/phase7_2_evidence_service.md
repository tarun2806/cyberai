# Phase 7.2 — Evidence Service

- **File:** `backend/app/core/evidence_service.py` (`EvidenceService`)
- **Capabilities:** Pydantic v2 validation, bounded JSON checks (`MAX_JSON_KEYS=200`), strict `tenant_id` matching (`PermissionError` on mismatch), idempotent UUID primary-key persistence (never overwrites existing records), incident association with same-tenant check, paginated listing, dashboard summary aggregation, and caller-owned transactions (`flush()` only, no `commit()`).
