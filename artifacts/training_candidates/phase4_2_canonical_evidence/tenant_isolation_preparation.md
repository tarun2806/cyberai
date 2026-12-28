# CyberAI — Phase 4.2 Tenant Isolation Preparation

- `tenant_id` field exists on `CanonicalEvidence` as `Optional[str] = None` — **no default/shared tenant identifier is invented**.
- **No database migrations** were created in Phase 4.2 (deferred to Phase 4.3).
- When multi-tenancy lands, authenticated Firebase claims / org membership will populate `tenant_id` server-side (never trusted from client body), and queries must reject `tenant_id IS NULL` for org-scoped resources.
