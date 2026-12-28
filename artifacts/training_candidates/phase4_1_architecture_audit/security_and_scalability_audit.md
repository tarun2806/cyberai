# CyberAI — Phase 4.1 Security & Scalability Audit

| Area | Current State | Risk / Recommendation |
|---|---|---|
| **Tenant isolation** | **Missing** (`0` `tenant_id` columns in `models.py`) | **CRITICAL** before multi-org onboarding — add `tenant_id` + query scoping + composite indexes |
| **RBAC & Auth** | Firebase Auth + `require_viewer`/`require_analyst` + WS auth | Implemented; add tenant-scoped permission checks |
| **Idempotency & Deduplication** | `SOARAction` idempotency keys + `DeduplicationEngine` (`300s` window) | Implemented; extend idempotency to evidence ingestion |
| **Queue / Async Scalability** | Synchronous in-request inference; no Celery/RQ/Kafka | Add async queue before high-volume desktop/browser agent telemetry |
| **Artifact Integrity** | SHA-256 verification via `artifacts_manifest.json` | Implemented & active |
| **Retention & PII** | No automated retention purge job | Add retention policy + privacy-safe entity hashing before multi-org rollout |
