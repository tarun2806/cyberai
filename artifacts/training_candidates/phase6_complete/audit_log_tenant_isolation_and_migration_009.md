# Phase 6 — Audit Log Tenant Isolation & Migration 009 Decision

## Decision: **DEFER / DO NOT CREATE Migration 009**

## Code Evidence

1. **Existing model (`backend/app/db/models.py`):** `AuditLog` does not have a top-level `tenant_id` column.
2. **Existing write path (`backend/app/db/crud.py:150-185`):** `create_audit_log()` builds a **SHA-256 hash chain** over canonical JSON containing `user_id`, `user_email`, `action`, `resource`, `ip_address`, `success`, `timestamp`, and **`metadata`**.
3. **Tenant attribution (`backend/app/security/tenant_context.py`):** `TenantAwareAuditService.record_event()` writes `tenant_id` inside `metadata` — meaning every tenant-scoped audit record already has cryptographically tamper-evident tenant attribution inside the hash chain.
4. **System-level events:** Legitimate system-level events exist without tenant context and must remain distinguishable.
5. **Risk of Migration 009 now:** Adding a nullable top-level `audit_logs.tenant_id` column would leave historical records `NULL` (providing zero retroactive attribution benefit over `metadata["tenant_id"]`), while modifying the hash-chain payload would break forensic verification against legacy rows.

## Guarantees & Future Path

- `GET /api/tenants/{tenant_id}/audit` enforces `export_reports`, filters strictly by `metadata["tenant_id"] == ctx.tenant_id`, and recursively redacts sensitive keys.
- Revisit adding an indexed top-level `audit_logs.tenant_id` column (versioning the hash-chain schema) only when audit volume warrants indexed SQL filtering.
