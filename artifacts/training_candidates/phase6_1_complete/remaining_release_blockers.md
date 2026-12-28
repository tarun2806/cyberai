# Phase 6.1 — Remaining Release Blockers

1. **Playwright E2E not executed:** Scaffolded (`playwright.config.ts`, `e2e/auth_and_tenant.spec.ts`), but `@playwright/test`, Chromium binaries, and a live seeded backend + auth test provider are not yet provisioned.
2. **Remaining 4 transitive HIGH advisories (`firebase@12` → `@firebase/firestore` → `@grpc/grpc-js`):** Fixing requires breaking major upgrade `firebase@13.5.1`. Server-side gRPC advisories do not affect Firebase client Web Auth over HTTPS, but should be upgraded in a dedicated task.
3. **Legacy route cutover (non-blocking for backend security, recommended for UX consistency):** `/dashboard/incidents`, `/dashboard/incidents/[incidentId]`, and `/dashboard/logs` attach `X-Tenant-ID` via `lib/api.ts` but still target `/api/incidents/...` and `/api/history`.
4. **Git integration pending explicit authorization:** `main` remains at `c3a83ae`; `ci/pg16-migration-check` remains unmerged at `632d609`; Phases 4–6.1 remain uncommitted locally.
