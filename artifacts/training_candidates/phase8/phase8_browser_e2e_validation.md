# Phase 8 — Browser E2E Validation

- **Classification:** `BLOCKED` (Docker Desktop daemon offline — `cyberai-redis` unavailable)
- Earlier live run of 22-scenario Playwright suite (`frontend/e2e/live_authenticated.spec.ts`) achieved `15 passed, 7 failed` (6 blocked solely by Redis offline / `HTTP 429`; 1 logout selector timing check).
- Frontend unit tests (`6/6`), `tsc --noEmit`, and `next build` (`17/17` static pages) all passed.
- **Repro command once Docker Desktop is started:**
  `docker run -d --rm --name cyberai-redis -p 127.0.0.1:6379:6379 redis:7-alpine && cd frontend && E2E_BASE_URL=http://localhost:3000 E2E_LIVE_STACK=1 npx playwright test e2e/live_authenticated.spec.ts`
