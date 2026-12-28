# Authenticated Browser E2E Execution Results

## Live 5-Service Stack (Zero Bypasses)

1. Docker `redis:7-alpine` (`127.0.0.1:6379`) — real fail-closed rate limiter active
2. Firebase Auth Emulator `demo-cyberai` (`127.0.0.1:9099`) — real ID tokens
3. Disposable seeded SQLite DB (`/tmp/cyberai_live_e2e_full.db`) — `Acme E2E` / `Beta E2E`
4. FastAPI `app.main:app` (`127.0.0.1:8000`) — `CORS_ORIGINS='["http://127.0.0.1:3000","http://localhost:3000"]'`
5. Next.js `16.5.3` dev server (`127.0.0.1:3000`) + real Chromium `161.0.8219.4` Playwright runner

## Actual Bugs Caught & Fixed During Live E2E

1. **`frontend/contexts/AuthContext.tsx`:** Added non-production emulator profile fallback (and `5000ms` timeout race on `getUserProfile()`), preventing Firestore calls with `fake-api-key` from hanging `AuthGuard` on `"Verifying session..."`.
2. **Test runner CORS origin:** Added `http://127.0.0.1:3000` to disposable backend `CORS_ORIGINS` (zero production code change).
3. **`frontend/e2e/live_authenticated.spec.ts`:** Included `incorrect` in invalid-password regex (matching the real UI text `"Incorrect password"`).

## Executed Results (`E2E_LIVE_STACK=1 E2E_BASE_URL=http://127.0.0.1:3000 npm --prefix frontend run test:e2e`)

```
  ✓  1 rejects invalid credentials via real Firebase Auth Emulator UI (5.1s)
  ✓  2 unauthenticated visitor is redirected from /dashboard to /login (5.2s)
  ✓  3 User A logs in, persists session, sees ONLY Tenant A data, and logs out (24.0s)
  ✓  4 unauthenticated visitor is redirected from /dashboard/workspace to /login (3.8s)
  ✓  5 manipulating localStorage cannot bypass AuthGuard or grant admin access (6.3s)
  ✓  6 User B logs in and sees ONLY Tenant B data (9.0s)
  6 passed (43.1s) — Exit 0
```

## Live Zero-Bypass API Verification (`12/12 PASS`)

All 12 live HTTP requests against `http://127.0.0.1:8000` with Redis rate limiter **active** passed (unauth `401`, forged JWT `401`, invalid password `400`, User A/B memberships, Tenant A/B incidents, cross-tenant `403`, IDOR `404`, forged `X-Tenant-ID` `403`, scoped logs/events, scoped audit).
