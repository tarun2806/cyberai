# Phase 6.1 — Audit Log Tenant Isolation & Migration 009 Decision

## Decision: **Option A — Keep Current Metadata-Based Attribution (Defer Migration 009)**

## Code Evidence

- **Single write choke point:** `grep -rn "create_audit_log\|AuditLog(" backend/app/` confirms all writes flow through `create_audit_log()` (`backend/app/db/crud.py:150`).
- **Deterministic full-metadata hash chain:**
  - Write path (`crud.py:169-185`): serializes `user_id`, `user_email`, `action`, `resource`, `ip_address`, `success`, `timestamp`, and the **entire `metadata` dict** with `json.dumps(..., sort_keys=True, separators=(',', ':'))` before SHA-256 chaining (`previous_hash + canonical_json`).
  - Verification path (`backend/app/core/audit_logger.py:82-95`): matches bit-for-bit.
- **Legitimate non-tenant events exist:** Four direct `create_audit_log()` calls in `backend/app/api/user_settings.py` (lines 98, 145, 230, 309) record user-level settings changes without tenant context.
- **Tenant-scoped reads (`GET /api/tenants/{tenant_id}/audit`):** Enforce `export_reports`, strictly match `isinstance(r.metadata_, dict) and r.metadata_.get("tenant_id") == ctx.tenant_id`, and recursively redact sensitive keys. Missing/malformed metadata or system-level events are **never** returned to a tenant.

## Why Migration 009 Is Deferred

A separate nullable top-level `audit_logs.tenant_id` column would leave historical rows `NULL` (providing zero retroactive attribution benefit over `metadata["tenant_id"]`) and would risk hash-chain confusion if included retroactively. Revisit only when audit table scale requires a SQL-indexed column alongside a versioned hash-chain schema.
