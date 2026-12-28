# Complete Git Change Inventory

- **Branch:** `main` @ `c3a83ae` (untouched).
- **CI branch:** `ci/pg16-migration-check` @ `632d609` (pushed, unmerged).
- **`git diff --check`:** Exit `0`.

## Classification

### Required Application Implementation
- **Backend:** `backend/app/agents/{confidence_agent,malware_agent,phishing_agent,soc_agent}.py`, `backend/app/api/tenant.py`, `backend/app/core/{canonical_evidence,incident_manager,incident_search}.py`, `backend/app/core/soar/service.py`, `backend/app/db/models.py`, `backend/app/main.py`, `backend/app/security/{firebase_auth,tenant_context,ws_auth}.py`, `backend/app/websocket_manager.py`.
- **Frontend:** `frontend/app/layout.tsx`, `frontend/app/dashboard/{workspace/page.tsx,incidents/page.tsx,logs/page.tsx}`, `frontend/components/{AuthGuard,SeverityBadge,Sidebar,TenantSwitcher,TopBar}.tsx`, `frontend/contexts/{AuthContext,SocketContext,TenantContext}.tsx`, `frontend/lib/{api,firebase,types/api}.ts`.

### Required Migrations & Config
- `backend/alembic/env.py`, `backend/alembic/versions/{006_phase5_search,007_phase43_multi_tenant,008_phase43_tenant_fks}.py`.
- `.github/workflows/{ci-quality-gate,postgresql-migration-check}.yml`.
- `firebase.json`, `backend/scripts/seed_e2e_tenants.py`.
- `frontend/{package.json,package-lock.json,tsconfig.json,vitest.config.ts,vitest.setup.ts,playwright.config.ts}`.

### Required Tests
- Backend: `test_phase354_remediation.py`, `test_phase412_fail_closed.py`, `test_phase42_canonical_evidence.py`, `test_phase43_multi_tenant.py`, `test_phase4_complete_security.py`, `test_phase51_mitre_mapping.py`, `test_phase63_audit_and_idor.py`, `test_postgresql_tenant_migration.py`, `test_ws_tenant_endpoint.py`.
- Frontend: `frontend/__tests__/security_and_tenant.test.tsx`, `frontend/e2e/{auth_and_tenant,live_authenticated}.spec.ts`.

### Generated / Exclude from PR (Not Deleted)
- `frontend/playwright-report/` (generated HTML report).
- `frontend/test-results/` (generated failure screenshots/traces).
- `frontend/AGENTS.md` (untracked, review before including).
