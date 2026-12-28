# Phase 6.2 — Release Blockers & Residual Risks

1. **Authenticated E2E scenarios pending Firebase Auth Emulator:** Unauthenticated redirect & forged-`localStorage` bypass tests passed in real Chromium; authenticated login/tenant-switch/WebSocket browser tests require a live Firebase Auth Emulator + seeded backend stack.
2. **Legacy route cutover:** `/dashboard/incidents`, `[incidentId]`, and `/dashboard/logs` attach `X-Tenant-ID` via `lib/api.ts` but still call `/api/incidents/...` and `/api/history`. Direct cutover to `/api/tenants/{tenant_id}/...` is recommended.
3. **Residual 4 transitive HIGH advisories (`firebase@12.8.0` → `@firebase/firestore@4.10.0` → `@grpc/grpc-js@1.9.16`):** Server-side gRPC advisories (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`) are unreachable in client-side HTTPS usage; breaking upgrade `firebase@13.5.1` deferred to a dedicated task.
4. **Git integration pending authorization:** `main` at `c3a83ae`, `ci/pg16-migration-check` at `632d609` (unmerged), Phases 4–6.2 uncommitted locally.
5. **Minor note:** `next start` prints a warning with `output: "standalone"` (use `node .next/standalone/server.js` in container/production runtimes).
