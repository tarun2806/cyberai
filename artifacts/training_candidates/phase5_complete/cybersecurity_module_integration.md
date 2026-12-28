# Phase 5 — Cybersecurity Module Integration

| Module | Route | Backend Endpoint Status | Notes |
|---|---|---|---|
| Tenant Workspace & Audit | `/dashboard/workspace` | Integrated (`/api/tenants/{tenant_id}/...`) | Live incidents, events, SOAR count, RBAC-gated audit trail, empty/error states |
| Phishing Detection | `/dashboard/phishing` | Existing integration preserved | URL/email analysis; production model blockers from Phase 3.3 remain documented |
| Malware Analysis | `/dashboard/malware` | Existing integration preserved | PE static analysis; fail-closed validation enforced in Phase 4.1.2 |
| Network Anomaly | `/dashboard/network` | Existing integration preserved | Strict 78-feature validator + HTTP 422 UI handling (Phase 3.5.4) |
| Incident Management | `/dashboard/incidents`, `[incidentId]` | Existing + `/api/tenants/...` wired | Full incident detail, notes, timeline, MITRE, related incidents |
| Attack Chains | `AttackChainTimeline.tsx` | Tenant-isolated on backend | Never merges events across tenants |
| SOAR | `ContainmentPanel.tsx`, `ActionHistory.tsx` | Tenant-isolated on backend | Playbooks, dry-run, confirmation token, cross-tenant denial audit |
