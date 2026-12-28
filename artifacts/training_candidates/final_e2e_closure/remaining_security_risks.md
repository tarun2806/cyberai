# Remaining Security Risks

1. **Authenticated multi-tenant browser E2E run pending:** Infrastructure (`firebase.json`, test-only emulator hooks, `seed_e2e_tenants.py`) is implemented and smoke-tested; executing the full authenticated two-tenant browser flow against the live emulator stack remains outstanding.
2. **4 transitive HIGH advisories (`firebase@12.8.0` → `@firebase/firestore@4.10.0` → `@grpc/grpc-js@1.9.16`):** Unreachable server-side gRPC advisories (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`); breaking upgrade `firebase@13.5.1` deferred.
3. **Migration 009 deferred:** `audit_logs.tenant_id` remains cryptographically hash-chained inside `metadata` JSON (tamper test verified).
4. **Pre-existing backend warnings (`1,430`):** Predominantly `datetime.utcnow()` and Pydantic v2 `Field(env=...)` deprecations.
