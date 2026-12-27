# Phase 4 — P0/P1 Security & Functional Recovery Plan

**Date:** 2026-08-09  
**Prerequisite:** Stage 3 structure is **FROZEN**. No renames, moves, V1/V2 cleanup, or architecture restructuring unless a P0 fix absolutely requires a one-line import/path correction inside existing modules.

**Execution model:** Approve this plan → implement in controlled batches → validate each batch before proceeding.

---

## Batch Overview

| Batch | Priority | Items | Goal |
|-------|----------|-------|------|
| **4A** | 🔴 P0 | 1–2 | Close security holes + restore threat persistence |
| **4B** | 🔴 P0 | 3–5 | Database truth + auth/env + runtime boot |
| **4C** | 🟠 P1 | 6–8 | Real dashboard data + health/test alignment + API hardening |
| **4D** | 🟠 P1 | 9 | Test suite that survives frozen architecture |
| **4E** | 🟡 P2 | 10 | Detection capability expansion (deferred) |

---

## 🔴 P0-1 — Secure the Forensic Verification Endpoint

### Problem
`GET /api/forensics/verify` is callable without authentication or RBAC. It reads the full `threat_events` chain, returns tamper details, and on `TAMPERED` status loops 10× `StateEngine.update_state(1.0)` — effectively a **unauthenticated DEFCON escalation primitive**.

### Exact File
`backend/app/api/forensics.py`

### Exact Function
`verify_history()` — line 11

### Root Cause
- No `Depends(require_admin)` / `Depends(require_analyst)` on the route.
- Route is not in `PUBLIC_PATHS`, but middleware only blocks *missing* tokens — any valid Firebase user (or bypassed auth in dev) can call it.
- More critically: **no auth dependency at all** on the handler; RBAC is never checked even when user is attached.
- Frontend `ForensicBadge.tsx` calls the endpoint with **plain `fetch`** (no Bearer token).

### Dependencies Affected
| Component | Impact |
|-----------|--------|
| `frontend/components/ForensicBadge.tsx` | Must switch to `authFetch` |
| `backend/app/core/state_engine.py` | Side-effect target of escalation loop |
| `backend/app/core/evidence_chain.py` | `verify_event_integrity()` — read-only, OK |
| Dashboard layout | Badge shown on main dashboard |

### Proposed Fix
1. Add `user_email: str = Depends(require_admin)` (or `require_analyst` if analysts should verify) to `verify_history()`.
2. Update `ForensicBadge.tsx` to use `authFetch('/api/forensics/verify')`.
3. Optionally rate-limit this endpoint in `middleware/rate_limit.py` config (admin-only, low frequency).
4. Do **not** move the module or rename the route.

### Tests Required
- `test_forensics_verify_requires_auth` — unauthenticated → 401
- `test_forensics_verify_requires_admin` — viewer/analyst token → 403 (if admin-only)
- `test_forensics_verify_admin_success` — admin token → 200 with `VERIFIED` or `TAMPERED`
- Frontend: manual verify badge loads when authenticated admin

---

## 🔴 P0-1b — Secure Unauthenticated Analytics (same batch)

### Problem
`GET /api/analytics/performance` has **no RBAC dependency**. Governance metrics (false-positive rates, resolution times) are publicly readable if auth middleware is bypassed or misconfigured.

### Exact File
`backend/app/api/analytics.py`

### Exact Function
`get_performance()` — line 30

### Root Cause
`submit_outcome()` correctly uses `require_analyst`; `get_performance()` does not.

### Proposed Fix
Add `dependencies=[Depends(require_analyst)]` or `user_email: str = Depends(require_analyst)`.

### Tests Required
- Unauthenticated → 401
- Viewer → 403
- Analyst → 200

---

## 🔴 P0-2 — Fix Scan Persistence to `threat_events`

### Problem
Network, malware, and phishing scan endpoints run inference but **never persist** results to `threat_events`. Only `POST /api/analyze` in `main.py` passes `db=db`.

### Exact Files & Functions

| File | Function | Issue |
|------|----------|-------|
| `backend/app/api/network.py` | `analyze_network()` L49 | `engine.analyze_event(..., audit_metadata=...)` — **no `db`** |
| `backend/app/api/malware.py` | `scan_malware()` L69 | same |
| `backend/app/api/phishing.py` | `scan_url()` L48, `analyze_email()` L94 | same |
| `backend/app/inference_engine.py` | `analyze_event()` L365–369 | `save_threat_event(db, result)` only when `db` is truthy |
| `backend/app/db/crud.py` | `save_threat_event()` L9 | Works correctly when called |
| `backend/app/main.py` | `analyze_event()` L148 | **Correct reference** — passes `db=db` |

### Root Cause
Stage 3B correctly wired singleton engine but domain API handlers were never updated to inject `Session = Depends(get_db)` and forward `db` to `analyze_event()`.

### Secondary Blocker (Runtime Bug)
`backend/app/inference_engine.py` L336:
```python
"ai_confidence": result["confidence"],  # NameError — dict self-reference during construction
```
This will crash **every** `analyze_event()` call that reaches response construction, including `/api/analyze`, even when `db` is passed.

### Proposed Fix
1. Add `db: Session = Depends(get_db)` to all three domain analyze handlers.
2. Pass `db=db` to `engine.analyze_event(...)`.
3. Fix L336: `"ai_confidence": float(confidence_data['agreement'] + confidence_data['confidence_adjustment'])` (compute before dict, or assign after).
4. Optionally broadcast via `websocket_manager.manager` for dashboard stream parity with `/api/analyze`.
5. Map `threat_type` in `save_threat_event()` based on endpoint (`/api/network/analyze` → `network`, etc.) — field exists on model but is not set in crud mapper.

### Dependencies Affected
| Component | Impact |
|-----------|--------|
| `threat_events` table | Will receive rows from domain scans |
| `GET /api/history` | Will show scan results |
| `GET /api/agent/status` → `get_system_stats()` | Counts will become real |
| `EvidenceChain.verify_event_integrity()` | More records to verify |
| Counterfactual simulator | Needs persisted `event_id` |

### Tests Required
- `test_network_analyze_persists_event` — POST `/api/network/analyze` → row in `threat_events`
- `test_malware_scan_persists_event`
- `test_phishing_scan_persists_event`
- `test_analyze_event_no_nameerror` — unit test for inference_engine response construction
- Verify `event_hash` / `previous_hash` chain after multiple scans

---

## 🔴 P0-3 — Fix Alembic / Database Migration Consistency

### Problem
Two competing schema sources: `Base.metadata.create_all()` in `main.py` L37 vs incomplete Alembic migration. Fresh deploy via Alembic alone will **not** create the runtime schema.

### Exact Files

| File | Role |
|------|------|
| `backend/app/main.py` | L37: `Base.metadata.create_all(bind=db_engine)` — bypasses Alembic |
| `backend/app/db/models.py` | Source of truth — 6 tables |
| `backend/alembic/versions/001_initial_schema.py` | Only 3 tables, stale shape |
| `backend/app/db/session.py` | Engine binding |
| `backend/alembic/env.py` | Migration runner |

### Schema Drift Detail

| Model (`models.py`) | Alembic `001_initial` | Gap |
|---------------------|----------------------|-----|
| `threat_events` | ❌ missing | Entire table absent from migration |
| `decision_outcomes` | ❌ missing | Entire table absent |
| `attack_chains` | ❌ missing | Entire table absent |
| `user_preferences` | ✅ present | Missing `updated_at` default alignment only |
| `audit_logs` | ⚠ partial | Missing `previous_hash`, `entry_hash`; has extra `error_message` not in model |
| `user_sessions` | ❌ wrong name | Migration creates `sessions`, model uses `user_sessions` |

### Root Cause
Early migration written for a subset of schema; runtime evolved via `create_all()`. Alembic never caught up.

### Proposed Fix
1. Create `002_full_runtime_schema.py` Alembic revision that:
   - Creates `threat_events`, `decision_outcomes`, `attack_chains`, `user_sessions`
   - Alters `audit_logs` to add hash-chain columns; drop orphan columns if safe
   - Does **not** rename existing frozen module paths
2. Remove `Base.metadata.create_all()` from `main.py` startup (or gate behind `ENVIRONMENT=development` with warning).
3. Document migration workflow in `backend/alembic/README.md`.
4. Add startup check: if tables missing, log CRITICAL and refuse boot in production.

### Dependencies Affected
- All CRUD in `db/crud.py`
- All API endpoints using `get_db`
- Forensic hash-chain verification
- pytest `conftest.py` (uses in-memory SQLite + create_all via model import chain)

### Tests Required
- `test_alembic_upgrade_head` — fresh SQLite, `alembic upgrade head`, all 6 tables exist
- `test_alembic_matches_models` — inspect columns on `threat_events`, `audit_logs`
- CI step: `alembic upgrade head && pytest`

---

## 🔴 P0-4 — Fix Firebase Configuration / Startup Handling

### Problem A — Backend
Firebase Admin SDK initializes at **module import time** and only supports `ApplicationDefault()`. Missing credentials → warning at import, but middleware rejects all non-public requests.

### Exact Files & Functions

| File | Function / Location | Issue |
|------|---------------------|-------|
| `backend/app/security/firebase_auth.py` | `get_firebase_app()` L26 | Called at module load L45–48 |
| `backend/app/security/firebase_auth.py` | `FirebaseAuthMiddleware.dispatch()` | Rejects all requests without valid token |
| `backend/app/config/settings.py` | `FIREBASE_CREDENTIALS_PATH` | Defined but **never used** by firebase_auth |
| `backend/.env.example` | commented credential path | Incomplete wiring |

### Problem B — Frontend
Firebase client initializes at module load; missing env vars → `auth/invalid-api-key` during Next.js static prerender because `layout.tsx` wraps all pages in `AuthProvider` → `SocketProvider` → imports `firebase.ts`.

### Exact Files & Functions

| File | Function / Location | Issue |
|------|---------------------|-------|
| `frontend/lib/firebase.ts` | module-level `initializeApp()` L49 | Runs during SSR/build |
| `frontend/lib/firebase.ts` | `isFirebaseConfigured()` L66 | Always returns `true` — lie |
| `frontend/app/layout.tsx` | RootLayout | Always mounts AuthProvider + SocketProvider |
| `frontend/contexts/SocketContext.tsx` | `connect()` | Depends on `auth.currentUser` |
| `frontend/.env.local.example` | placeholder values | No build-time fallback documented |

### Root Cause
No lazy/deferred initialization; no dev-mode auth bypass aligned between frontend and backend; settings field unused.

### Proposed Fix
**Backend (minimal, in-place):**
1. In `get_firebase_app()`: if `settings.FIREBASE_CREDENTIALS_PATH` set, use `credentials.Certificate(path)`; else `ApplicationDefault()`.
2. Lazy-init on first middleware request, not module import.
3. Add `AUTH_DISABLED=true` dev flag (both `.env.example` files) that attaches a mock `request.state.user` — **development only**, logged loudly.

**Frontend (minimal, in-place):**
1. Guard `initializeApp`: if env vars missing, export stub `auth` object and skip Firestore calls.
2. Fix `isFirebaseConfigured()` to check required env vars.
3. Make `AuthProvider` / `SocketProvider` no-op when Firebase not configured (dev/build).
4. Consider dynamic import of Firebase only in client components (not in root layout chain) — may require small change to `layout.tsx` only, not file moves.

### Tests Required
- Backend: startup without credentials + `AUTH_DISABLED=true` → `/api/health` 200
- Backend: startup with invalid credentials + auth enabled → clear error message
- Frontend: `next build` succeeds without `.env.local` (stub mode)
- Frontend: `next build` succeeds with valid `.env.local`
- Integration: authenticated `authFetch` passes token → 200 on protected route

---

## 🔴 P0-5 — Fix SHAP/llvmlite Environment Compatibility

### Problem
Application cannot import `app.main` because `shap` → `numba` → `llvmlite` fails at native library load. Blocks pytest, FastAPI startup, and 9/36 module imports.

### Exact Files & Import Chain

```text
main.py
  → inference_engine.py L15
    → core/xai_engine.py L2
      → core/shap_engine.py L1  ← `import shap` (module level)
        → shap → numba → llvmlite (OSError)
```

### Root Cause
- Eager `import shap` at module level in `shap_engine.py`.
- `ExplainEngine.__init__` always constructs `SHAPEngine()`.
- `InferenceEngine.__init__` always constructs `ExplainEngine()`.
- Environment: Python 3.14 + arm64/x86_64 llvmlite wheel mismatch.
- `requirements.txt` pins `shap>=0.43.0` but not compatible Python/llvmlite matrix.

### Proposed Fix
1. **Lazy import** in `shap_engine.py`: move `import shap` inside methods that need it.
2. **Graceful degradation** in `xai_engine.py`: if SHAP unavailable, `deep_explain()` returns heuristic-only; log once at WARNING.
3. Pin in `requirements.txt`: document supported Python (3.10–3.12), add `llvmlite`/`numba` compatible pins or mark SHAP optional.
4. Add `START_BACKEND.sh` / README note: use Python 3.11 venv for production.
5. Do **not** remove SHAP or rename `shap_engine.py` (frozen names).

### Dependencies Affected
- All modules importing `InferenceEngine`
- pytest collection via `conftest.py`
- FORENSIC explain mode in `orchestration_agent`

### Tests Required
- `test_app_imports_without_shap` — mock/shim shap unavailable → `from app.main import app` succeeds
- `test_explain_engine_heuristic_fallback` — XAI returns heuristic when SHAP missing
- Environment smoke: `python -c "from app.main import app"` on target Python version
- Full SHAP test (optional marker `@pytest.mark.shap`) on CI matrix with compatible env

---

## 🟠 P1-6 — Connect Dashboard to Real Backend Data

### Problem
Dashboard displays hardcoded mock stats despite a working backend endpoint.

### Exact Files & Functions

| File | Function / Location | Issue |
|------|---------------------|-------|
| `frontend/app/dashboard/page.tsx` | `useEffect` L70–80 | Hardcoded stats `{ threats_count: 47, ... }` |
| `backend/app/api/agent.py` | `get_status()` L16 | Returns real `get_system_stats(db)` — **already implemented** |
| `frontend/app/dashboard/logs/page.tsx` | `useEffect` L24–37 | Entire mock log array |
| `backend/app/main.py` | `get_history()` L123 | Real endpoint exists, unused by logs page |
| `frontend/lib/api.ts` | `authFetch`, `apiGet` | Should be used instead of mock |

### Root Cause
UI built before backend wiring; `/api/agent/status` never called from dashboard.

### Proposed Fix
1. `dashboard/page.tsx`: replace mock with `apiGet('/api/agent/status')` via `authFetch`.
2. `logs/page.tsx`: fetch `GET /api/history` and map to `LogEntry` shape (or create thin adapter).
3. Add loading/error states (reuse patterns from `settings/page.tsx`).
4. After P0-2, stats will reflect persisted scans automatically.

### Tests Required
- Manual: dashboard shows 0/N from empty DB, increments after scan
- Optional Playwright/component test: mock fetch → stats render
- Backend already covered once persistence tests pass

---

## 🟠 P1-7 — Fix Health Endpoint / Test Mismatch

### Problem
Test expects `"healthy"`; endpoint returns `"online"`.

### Exact Files

| File | Function | Returns |
|------|----------|---------|
| `backend/app/api/health.py` | `health_check()` L39 | `"status": "online"` |
| `backend/tests/test_health.py` | `test_health_check()` L14 | asserts `"healthy"` |

### Proposed Fix
**Option A (recommended):** Change test to assert `"online"` (matches implementation).  
**Option B:** Change endpoint to return `"healthy"` when DB+Redis+models OK, `"degraded"` otherwise.

Also align sub-status keys: endpoint returns `database`, `redis`, `models_loaded`; test only checks top-level `status`.

### Tests Required
- Update `test_health.py` to match chosen contract
- Add assertions for `database`, `models_loaded` keys

---

## 🟠 P1-8 — Remaining API / Runtime Issues

### 8a — Decision attestation audit log not persisted

| File | Function | Issue |
|------|----------|-------|
| `backend/app/api/decision.py` | `attest_decision()` L59–68 | Creates `AuditLog(...)` but never `db.add()` / `commit()` |

**Fix:** Use `create_audit_log(db, {...})` from crud.  
**Test:** POST attest → row in `audit_logs`.

### 8b — Frontend unauthenticated fetch on protected routes

| File | Endpoint |
|------|----------|
| `ForensicBadge.tsx` | `/api/forensics/verify` |
| `DecisionTimeline.tsx` | `/api/decision/{id}/attest` |
| `CounterfactualSimulator.tsx` | `/api/scenarios/simulate/{id}` |
| `malware/page.tsx` | `/api/malware/scan` |
| `phishing/page.tsx` | `/api/phishing/*` |
| `ai-autopilot/page.tsx` | `/api/agent/chat` |

**Fix:** Replace raw `fetch` with `authFetch` / `apiPost` from `lib/api.ts`.  
**Test:** Manual with auth enabled → 401 without token, 200 with token.

### 8c — RBAC email mapping disconnected from Firebase roles

| File | Issue |
|------|-------|
| `backend/app/security/rbac.py` | `get_user_role()` reads `config/system.yaml` email map |
| `frontend/lib/firebase.ts` | Roles stored in Firestore |
| `backend/app/security/firebase_auth.py` | Token claims don't include role |

Backend RBAC and frontend Firestore roles can disagree.  
**Fix (minimal):** Document that `system.yaml` is authoritative for backend RBAC; add admin email sync script or custom Firebase claim hook — **do not restructure auth modules**.

### 8d — `inference_engine.py` L336 self-reference

Listed under P0-2; must be fixed in Batch 4A.

---

## 🟠 P1-9 — Add Proper Tests

### Problem
pytest cannot collect tests because `conftest.py` imports `app.main` which triggers SHAP failure (P0-5). Even after SHAP fix, integration tests are minimal (2 files, health assertion wrong).

### Exact Files

| File | Issue |
|------|-------|
| `backend/tests/conftest.py` | L11: `from app.main import app` — eager import |
| `backend/tests/test_health.py` | Wrong assertion |
| `backend/tests/test_crud.py` | Good CRUD coverage but no API integration |

### Proposed Test Additions (after 4A–4B)

| Test File | Coverage |
|-----------|----------|
| `test_forensics_auth.py` | P0-1 |
| `test_analytics_auth.py` | P0-1b |
| `test_scan_persistence.py` | P0-2 (network, malware, phishing) |
| `test_inference_engine.py` | Response construction, no NameError |
| `test_alembic_schema.py` | P0-3 |
| `test_health.py` | Fixed contract (P1-7) |
| `test_api_auth.py` | 401/403 matrix for protected routes |
| `test_decision_attest.py` | P1-8a audit persistence |

### Test Infrastructure
- Fix SHAP (P0-5) first so collection works.
- Consider `pytest` fixture that overrides `get_db` (already in conftest) — keep pattern.
- Add `pytest.ini` marker: `integration`, `shap`, `firebase`.
- Do **not** restructure test directory.

---

## 🟡 P2-10 — Detection Capability Expansion (Deferred)

Not in Phase 4 scope. Only after 4A–4D pass:

- Expand feature extraction in domain agents
- Retrain/replace models
- Add new threat types
- LLM forensics improvements

**Constraint:** Modify existing `agents/`, `inference_engine.py`, `model_loader.py` — no parallel implementations.

---

## Execution Order (Recommended)

```text
Batch 4A (security + persistence blockers)
  ├── P0-1  forensics auth + ForensicBadge authFetch
  ├── P0-1b analytics auth
  ├── P0-2  db injection in network/malware/phishing
  └── P0-2  inference_engine L336 NameError fix

Batch 4B (infrastructure)
  ├── P0-5  SHAP lazy import (unblocks tests + startup)
  ├── P0-4  Firebase lazy init + dev bypass + frontend stub
  └── P0-3  Alembic migration 002 + remove create_all

Batch 4C (product hardening)
  ├── P1-6  dashboard + logs real data
  ├── P1-7  health test/endpoint alignment
  └── P1-8  decision audit, frontend authFetch sweep, RBAC doc

Batch 4D (tests)
  └── P1-9  full test matrix per above

Batch 4E (future)
  └── P2-10 detection expansion
```

---

## Constraints Checklist (Agent Must Follow)

- [ ] No new `api/v1` or `api/v2` directories
- [ ] No file renames or moves unless explicitly listed above (none required)
- [ ] No duplicate engines, schemas, or simulators
- [ ] No ML artifact renames (`*_v2.pkl` stays)
- [ ] Fixes are surgical edits inside canonical modules
- [ ] Each batch gets its own PR with test evidence
- [ ] Update `STAGE_3_FINAL_REPORT.md` only with validation notes — not structure changes

---

## Approval Gate

Before any code changes:

1. Review this plan
2. Confirm RBAC choice for forensics (`admin` vs `analyst`)
3. Confirm health status vocabulary (`online` vs `healthy`)
4. Confirm dev auth bypass acceptable for local development
5. Approve batch order (4A → 4B → 4C → 4D)

**Status:** AWAITING APPROVAL
