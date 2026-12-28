# Phase 4 — SOAR Tenant Security Report

## Changes Implemented (`backend/app/core/soar/service.py`)

- `get_available_playbooks(incident_id, db, tenant_ctx=None)` enforces `assert_same_tenant(incident.tenant_id, tenant_ctx)` (`HTTP 403` on mismatch).
- `create_action(incident_id, request, user_email, db, tenant_ctx=None)`:
  1. Preserves existing RBAC check (`Role.ADMIN` / `Role.ANALYST` only).
  2. Verifies `assert_same_tenant(incident.tenant_id, tenant_ctx)` and records `SOAR_CROSS_TENANT_DENIED` via `TenantAwareAuditService` on mismatch.
  3. Inherits `action.tenant_id = resolved_tenant_id or incident.tenant_id`.
  4. Scopes idempotency keys as `{tenant_id}:{base_key}` so tenants cannot collide or leak action records via shared idempotency keys.
  5. Preserves confirmation tokens, dry-run simulation, and atomic persistence.

## Verified Behavior

- Cross-tenant `get_available_playbooks` → `HTTP 403`.
- Cross-tenant `create_action("IP_ISOLATION", dry_run=True)` → `HTTP 403` + `SOAR_CROSS_TENANT_DENIED` audit entry persisted.
- Same-tenant `create_action("IP_ISOLATION", dry_run=True)` → `DRY_RUN` action stored with `tenant_id == "tenant-a"`.
