# Phase 3A Rename Report

**Scope:** File renames only. No runtime behavior changes, no Phase 3B–3D work.

## Renamed Files

| Old Path | New Path | Reason |
|----------|----------|--------|
| `backend/app/api/settings.py` | `backend/app/api/user_settings.py` | Avoids collision with `config/settings.py` (env config vs user-prefs API) |
| `backend/app/core/explain_engine.py` | `backend/app/core/xai_engine.py` | Clarifies ML/XAI responsibility |
| `backend/app/core/explanation_renderer.py` | `backend/app/core/decision_narrator.py` | Clarifies human-readable prose generation |
| `backend/app/core/audit.py` | `backend/app/core/audit_logger.py` | Clarifies audit-log hash-chain role |

**HTTP routes unchanged:** All endpoints remain at `/api/settings/*`.

**Class names unchanged:** `ExplainEngine`, `ExplanationRenderer`, `Auditor` (file rename only).

**ML `v2` artifacts untouched:** No changes to model files or training scripts.

---

## Python Import Updates

| File | Change |
|------|--------|
| `backend/app/main.py` | `settings as settings_api` → `user_settings as user_settings_api`; `core.audit` → `core.audit_logger` |
| `backend/app/inference_engine.py` | `core.explain_engine` → `core.xai_engine`; `core.audit` → `core.audit_logger` |
| `backend/app/agents/soc_agent.py` | `core.explain_engine` → `core.xai_engine` |
| `backend/app/api/agent.py` | `core.explanation_renderer` → `core.decision_narrator` |
| `backend/scripts/validate_forensic_audit.py` | `app.core.audit` → `app.core.audit_logger` |

---

## Documentation Updates

| File | Change |
|------|--------|
| `API_CONSOLIDATION_REPORT.md` | Updated current-structure references to new module names |

---

## Unchanged (intentionally)

| Item | Notes |
|------|-------|
| `/api/settings/*` HTTP paths | API surface unchanged |
| `frontend/app/dashboard/settings/page.tsx` | Calls `/api/settings/*` routes, not Python modules |
| `backend/app/config/settings.py` | Env/Pydantic settings — separate concern |
| `self.explain_engine` instance attrs | Internal variable names, not module paths |
| ML artifact names (`*_v2.pkl`, `train_*_v2.py`) | Deferred per Stage 3 plan |

---

## Validation Results

| Check | Result |
|-------|--------|
| `python3 -m compileall backend/app backend/scripts backend/tests` | **PASS** (61 files) |
| `app.core.audit_logger` import | **PASS** |
| `app.core.decision_narrator` import | **PASS** |
| `app.api.user_settings` import | **PASS** |
| `app.core.xai_engine` module path | **PASS** (resolves; full import requires SHAP/llvmlite runtime) |
| Old module paths removed | **PASS** — no `app.core.audit`, `explain_engine`, `explanation_renderer`, or `api.settings` |
| Stale Python import grep | **PASS** — zero stale `from ...explain_engine/explanation_renderer/core.audit` imports |
| Frontend/TSX changes | **None required** — HTTP routes unchanged at `/api/settings/*` |
| ML `v2` artifacts | **Untouched** |

**Note:** Full `from app.main import app` requires SHAP/llvmlite in the runtime environment (pre-existing dependency issue, unrelated to Phase 3A renames).
