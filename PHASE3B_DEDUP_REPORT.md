# Phase 3B Structural Dedup Report

**Scope:** Singleton engine injection, shared engine instances, rate_limit import fix. No Phase 3C–3D work.

## Changes

### 1. InferenceEngine singleton (`dependencies.py` — new)

Created `backend/app/dependencies.py` with:
- `get_inference_engine()` — returns the registered singleton (lazy-init fallback for tests/scripts)
- `set_inference_engine(engine)` — called once from `main.py` at startup

### 2. API routers use shared singleton

| File | Before | After |
|------|--------|-------|
| `backend/app/api/network.py` | `InferenceEngine(mode=...)` per request | `get_inference_engine()` |
| `backend/app/api/malware.py` | `InferenceEngine(mode=...)` per request | `get_inference_engine()` |
| `backend/app/api/phishing.py` | `InferenceEngine(mode=...)` per request | `get_inference_engine()` |
| `backend/app/api/scenarios.py` | lazy `from ..main import engine` | `get_inference_engine()` |

### 3. `main.py` registers singleton

```python
inference_engine = InferenceEngine(mode=settings.MODE)
set_inference_engine(inference_engine)
```

Renamed local variable `engine` → `inference_engine` (avoids clash with SQLAlchemy `db_engine`).

### 4. Shared TemporalEngine

| File | Change |
|------|--------|
| `inference_engine.py` | `SOCAgent(temporal_engine=self.temporal_engine)` |
| `agents/soc_agent.py` | Accepts `temporal_engine`, passes to `NetworkAgent` |
| `agents/network_agent.py` | Accepts optional `temporal_engine` (fallback only for isolated use) |

Result: `InferenceEngine.temporal_engine` and `NetworkAgent.temporal_engine` are the **same instance** in production.

### 5. ExplainEngine dedup

| File | Change |
|------|--------|
| `agents/soc_agent.py` | Removed unused `self.explain_engine = ExplainEngine()` |

`ExplainEngine` now exists only on `InferenceEngine` (where it is actually used).

### 6. rate_limit import fix

| File | Change |
|------|--------|
| `middleware/rate_limit.py` | `from .core.redis_client` → `from ..core.redis_client` |

---

## Architecture After 3B

```
main.py
  └── inference_engine (ONE instance)
        ├── registered via set_inference_engine()
        ├── used by /api/analyze
        ├── used by network/malware/phishing APIs via get_inference_engine()
        ├── used by scenarios via get_inference_engine()
        ├── explain_engine (ONE)
        └── temporal_engine (ONE)
              └── shared with NetworkAgent via SOCAgent
```

---

## Unchanged (intentionally)

| Item | Notes |
|------|-------|
| `scripts/validate_c2_beaconing.py` | Standalone script; creates its own engine for demo mode |
| ML `v2` artifact names | Untouched |
| Hash-chain extraction | Deferred (optional, per plan) |
| Simulators / schemas | Phase 3C / 3D |

---

## Validation

| Check | Result |
|-------|--------|
| `python3 -m compileall app scripts tests` | **PASS** |
| `from app.middleware.rate_limit import RateLimitMiddleware` | **PASS** |
| Stale `InferenceEngine()` in API modules | **PASS** — zero per-request constructors remain |
| Stale `from ..main import engine` | **PASS** — removed from scenarios |
| Full runtime import chain | Requires SHAP/llvmlite (pre-existing env issue) |
