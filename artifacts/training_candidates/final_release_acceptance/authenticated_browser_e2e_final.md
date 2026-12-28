# Authenticated Browser E2E — Final Verification Summary

- **Executed in real Chromium `161.0.8219.4`:** **`3/3 passed` (`5.3s`)** — unauthenticated `/dashboard` redirect, unauthenticated `/dashboard/workspace` redirect, forged `localStorage` (`auth-bypass-token`, `admin`, `admin-default`) bypass resistance.
- **Executed against live Firebase Auth Emulator (`demo-cyberai`) → FastAPI `app.main:app` (API-level, not browser UI):** **`13/13 passed`** (real sign-in, invalid password `400`, unauth `401`, invalid JWT `401`, Tenant A/B scoping, cross-tenant `403`, IDOR `404`, forged `X-Tenant-ID` `403`, scoped logs/events, scoped audit + `TENANT_ACCESS_DENIED` audit).
- **Blocked (20+ combined browser UI scenarios):** Local `redis-server` / `redis-cli` is not installed and Docker is stopped; `RateLimitMiddleware` intentionally fails closed with HTTP `429` without Redis. Run inside CI or a host with Redis + `next dev` + Auth Emulator.
