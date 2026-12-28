# CyberAI — Phase 4.3 Tenant Data Ownership Matrix

| Model / Table | Ownership | `tenant_id` Column | Legacy Row Policy |
|---|---|---|---|
| `Tenant` (`tenants`) | Root workspace entity | PK (`id`) | New table |
| `UserTenantMembership` (`user_tenant_memberships`) | User↔Tenant link | Required FK (`RESTRICT`) | New table |
| `ThreatEvent` (`threat_events`) | Tenant-owned | Nullable FK (`RESTRICT`) | Keep `NULL` until verified owner |
| `Incident` (`incidents`) | Tenant-owned | Nullable FK (`RESTRICT`) | Keep `NULL` until verified owner |
| `IncidentNote` (`incident_notes`) | Tenant-owned | Nullable FK (`RESTRICT`) | Keep `NULL` until verified owner |
| `SOARAction` (`soar_actions`) | Tenant-owned | Nullable FK (`RESTRICT`) | Keep `NULL` until verified owner |
| `DecisionOutcome`, `AuditLog`, `UserPreference`, `UserSession`, `AttackChain` | Deferred / user-or-system | Not migrated in 4.3 | Documented in blocker registry |
