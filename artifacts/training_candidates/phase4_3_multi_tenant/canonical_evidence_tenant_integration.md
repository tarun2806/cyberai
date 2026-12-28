# CyberAI — Phase 4.3 Canonical Evidence Tenant Integration

- `CanonicalEvidence` (`schema_version="1.0"`) retains `tenant_id: Optional[str] = None` for pre-migration compatibility.
- `bind_evidence_tenant(evidence, ctx)` attaches the server-verified `ctx.tenant_id` without trusting client input, and rejects `ctx=None` with `TenantAccessError (403)`.
- Cross-tenant evidence merging is prohibited by `assert_same_tenant()`.
