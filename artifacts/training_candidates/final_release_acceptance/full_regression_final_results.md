# Full Regression — Final Results

| Suite | Command / Source | Result |
|---|---|---|
| Backend Full Suite | `python3 -m pytest backend/tests -q --no-cov` | **`331 passed, 4 skipped, 1434 warnings in 7.30s`** |
| WebSocket Tenant Endpoint | `backend/tests/test_ws_tenant_endpoint.py` | **PASS** |
| WebSocket Pub/Sub | `backend/tests/test_phase4b2_websocket_pubsub.py` | **`12/12 passed`** |
| Multi-Tenant & Security | `test_phase43_multi_tenant.py` + `test_phase4_complete_security.py` + `test_phase63_audit_and_idor.py` | **`23/23 passed`** |
| Live Auth Emulator → FastAPI | `demo-cyberai` (`127.0.0.1:9099`) → `app.main:app` | **`13/13 passed`** |
| Live PostgreSQL 16.16 CI | Run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) (`ci/pg16-migration-check` @ `632d609`) | **`1 passed, 16 warnings in 1.77s`** |
| Frontend Unit (Vitest `4.1.12`) | `npm --prefix frontend run test:unit` | **`6 passed (6)`** (`2.54s`) |
| Frontend TypeScript | `npm --prefix frontend run typecheck` | Exit `0` |
| Frontend Build (Next.js `16.5.3`) | `npm --prefix frontend run build` | Exit `0` (`17/17` static pages) |
| Playwright Chromium E2E | `npm --prefix frontend run test:e2e` | **`3/3 passed`** (`5.3s`) |
| `npm audit` | `npm --prefix frontend audit --json` | **`4 high, 0 critical, 0 moderate, 0 low`** |
| Diff Check | `git diff --check` | Exit `0` |
