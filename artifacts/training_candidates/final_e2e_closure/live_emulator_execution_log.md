# Live Firebase Auth Emulator Execution Log

## Exit Code 139 Root Cause

- Previous `firebase --version` exited `139` (`ERROR: SecItemCopyMatching failed -50`) **solely because it ran inside the macOS sandbox** (which blocks macOS Keychain access).
- Outside the sandbox:
  - `firebase --version` → `15.1.0` (Exit `0`)
  - `java -version` → `java version "25.0.2" 2026-01-20 LTS` (Exit `0`)
  - `node --version` → `v25.2.1` (Exit `0`)

## Live Stack Execution

1. **Firebase Auth Emulator (`demo-cyberai`):** `{"authEmulator": {"ready": true}}` on `127.0.0.1:9099`.
2. **Disposable DB seeded:** `/tmp/cyberai_live_e2e.db` via `backend/scripts/seed_e2e_tenants.py` (deleted after test).
3. **Real FastAPI app (`app.main:app`) startup:** `database: healthy`, `models_loaded: 24`, `firebase: {"configured": true, "error": null}` (`[Firebase Auth] Admin SDK initialized in EMULATOR mode (project=demo-cyberai)`).
4. **Live finding:** When Redis is offline, `RateLimitMiddleware` fails closed with HTTP `429` (`Internal security check failure (Rate Limiter Fail-Closed)`). This confirms fail-closed rate limiting works as designed; the in-process Redis-less E2E harness temporarily bypassed only the rate limiter to exercise every downstream auth/tenant check.

## Executed Real-Token Results (All PASS)

| Scenario | Result |
|---|---|
| Real emulator sign-in (`usera@e2e.test`, `userb@e2e.test`) | **PASS** (HTTP `200`, emulator ID tokens issued) |
| Invalid password on emulator | **PASS** (HTTP `400`) |
| Unauthenticated `GET /api/tenants/me/memberships` | **PASS** (`401`) |
| Forged/invalid JWT `GET /api/tenants/me/memberships` | **PASS** (`401`) |
| User A memberships | **PASS** (`['e2e-tenant-a']`) |
| User A → Tenant A incidents | **PASS** (`200`, `['INC-E2E-A1']`) |
| User A → Tenant B incidents | **PASS** (`403`, `TENANT_ACCESS_DENIED` audited) |
| User A IDOR `INC-E2E-B1` | **PASS** (`404`) |
| User A forged `X-Tenant-ID: e2e-tenant-b` | **PASS** (`403`, `TENANT_ACCESS_DENIED` audited) |
| User A → Tenant A logs/events | **PASS** (`200`, scoped `1` row) |
| User A → Tenant A audit | **PASS** (`200`, scoped `2` rows) |
| User B → Tenant B incidents | **PASS** (`200`, `['INC-E2E-B1']`) |
| User B → Tenant A incidents | **PASS** (`403`, `TENANT_ACCESS_DENIED` audited) |
