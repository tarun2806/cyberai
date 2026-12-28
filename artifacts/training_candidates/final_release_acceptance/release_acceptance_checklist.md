# Release Acceptance Checklist

| Criterion | Status | Evidence |
|---|---|---|
| Production auth bypasses removed | **PASS** | Zero matches across `frontend/` & `backend/app/`; Vitest + Chromium verified |
| Multi-tenant backend API & IDOR isolation | **PASS** | `23/23` unit/integration + `13/13` live Auth Emulator checks |
| WebSocket tenant room isolation | **PASS** | `/ws/threat-stream` fixed; `test_ws_tenant_endpoint.py` + `12/12` Pub/Sub |
| Audit hash-chain tamper detection | **PASS** | `test_phase63_audit_and_idor.py` (`2/2`); Migration `009` safely deferred |
| Frontend tenant UI cutover (`workspace`, `incidents`, `logs`) | **PASS** | All three use `/api/tenants/{tenant_id}/...` with `tenantEpoch` reset |
| Database FK integrity (SQLite + PostgreSQL 16.16) | **PASS** | `008_phase43_tenant_fks`; CI run `52247363171` (`632d609`) |
| Backend & frontend regression green | **PASS** | `331` pytest, `6` Vitest, `3` Chromium, `tsc`, `next@16.5.3` build |
| 20+ authenticated browser UI E2E tests | **BLOCKED** | `redis-server` not installed locally; requires Redis + `next dev` + emulator |
| PostgreSQL CI re-run on final candidate commit | **PENDING** | Re-run on PR upon authorized Git integration |
| Release-owner sign-off on 4 `firebase@12` gRPC advisories | **PENDING** | Documented in `npm_security_final_disposition.md` |
