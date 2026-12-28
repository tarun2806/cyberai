# Phase 4 — Audit Logging Security Report

`TenantAwareAuditService` (in `backend/app/security/tenant_context.py`) wraps `Auditor.log_event()`:

- Tags every record with `tenant_id`, `outcome` (`SUCCESS` / `DENIED`), `request_id`, `actor_id`, `actor_email`, `resource`, and `ip_address`.
- Recursively redacts sensitive keys (`password`, `passwd`, `secret`, `token`, `access_token`, `refresh_token`, `id_token`, `authorization`, `api_key`, `apikey`, `private_key`, `cookie`) to `"[REDACTED]"`.
- Records authorization failures (`TENANT_ACCESS_DENIED`, `SOAR_CROSS_TENANT_DENIED`) and state changes (`INCIDENT_NOTE_ADDED`).
- `GET /api/tenants/{tenant_id}/audit` requires `export_reports`, filters strictly to `metadata["tenant_id"] == ctx.tenant_id`, and re-sanitizes output payloads.
- Verified in `test_rest_notes_events_audit_isolation` and `test_soar_cross_tenant_blocked_and_same_tenant_allowed`.
