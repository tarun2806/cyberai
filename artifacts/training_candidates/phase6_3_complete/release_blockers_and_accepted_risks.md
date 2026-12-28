# Phase 6.3 — Release Blockers & Accepted Risks

## Remaining Blocker for Full Production Release

1. **Authenticated Firebase Auth Emulator Playwright E2E tests:** Unauthenticated redirect & forged-`localStorage` bypass tests pass in real Chromium (`3/3`), and backend multi-tenant API/WS/SOAR/audit security is verified (`23/23` dedicated tests + `330` total backend passes). However, no `firebase.json` emulator config or live seeded auth stack is checked in, so the 15+ authenticated browser scenarios were **not** executed.

## Accepted / Deferred Residual Risks

1. **4 transitive HIGH advisories (`firebase@12.8.0` → `@firebase/firestore@4.10.0` → `@grpc/grpc-js@1.9.16`):** Unreachable server-side gRPC advisories (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`); breaking upgrade `firebase@13.5.1` deferred.
2. **Migration 009 (`audit_logs.tenant_id`):** Deferred; `metadata["tenant_id"]` is cryptographically protected by the SHA-256 hash chain (tamper test verified).
3. **Pre-existing backend warnings (`1,430`):** Predominantly `datetime.utcnow()` and Pydantic v2 `Field(env=...)` deprecations.
4. **Git integration:** `main` remains at `c3a83ae`; `ci/pg16-migration-check` remains unmerged at `632d609`; Phases 4–6.3 remain uncommitted locally pending explicit authorization.
