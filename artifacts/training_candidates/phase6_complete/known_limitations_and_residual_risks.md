# Phase 6 — Known Limitations and Residual Risks

1. **Playwright browser E2E not executed:** No Playwright Chromium binary + live test backend/Firebase emulator environment was provisioned in this phase.
2. **Legacy frontend pages still hitting non-prefixed routes:** `/dashboard/incidents`, `/dashboard/incidents/[incidentId]`, and `/dashboard/logs` automatically attach `X-Tenant-ID` via `lib/api.ts`, but still call `/api/incidents/...` and `/api/history`. Cutover to `/api/tenants/{tenant_id}/...` is recommended as a follow-up.
3. **`npm audit` vulnerabilities reported on install:** `npm install` reported `25 vulnerabilities (1 low, 7 moderate, 13 high, 4 critical)` in transitive packages; review with `npm audit` before production release.
4. **Pre-existing backend warnings (`1,422`):** Predominantly `datetime.utcnow()` and Pydantic v2 `Field(env=...)` deprecations across legacy modules.
5. **Migration 009 deferred:** `audit_logs.tenant_id` remains inside the SHA-256 hash-chained `metadata` JSON to preserve legacy forensic chain integrity.
6. **Git state:** `main` remains at `c3a83ae`; `ci/pg16-migration-check` remains unmerged at `632d609`; Phases 4, 5, and 6 changes remain uncommitted pending explicit release approval.
