# CyberAI — Phase 4.3 Tenant Architecture Design

```text
User (Firebase uid)
 ├── Personal Tenant (tenant_type="personal")
 └── Organization Memberships (UserTenantMembership: user_id + tenant_id, unique)
       ├── Organization A (role: owner | admin | analyst | viewer, status: active | inactive | revoked)
       └── Organization B

Tenant
 ├── ThreatEvent (tenant_id nullable FK -> tenants.id, RESTRICT)
 ├── Incident    (tenant_id nullable FK -> tenants.id, RESTRICT)
 ├── IncidentNote (tenant_id nullable FK -> tenants.id, RESTRICT)
 └── SOARAction  (tenant_id nullable FK -> tenants.id, RESTRICT)
```

- Zero implicit/default/global tenant identifiers.
- Every protected tenant operation resolves membership server-side via `resolve_tenant_context()`.
