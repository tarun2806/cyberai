# CyberAI — API Version Consolidation Report

**Date:** 2026-04-08
**Status:** COMPLETE ✅
**Objective:** Eliminate all API version duplication (v1/v2/legacy) and consolidate the project into ONE clean canonical implementation per feature.

---

## 1. Removed Versions

| Removed | Replaced By | Reason |
|---------|-------------|--------|
| `backend/app/api/v1/__init__.py` | *Deleted* | Empty package marker, no exports. V1 only ever contained `agent.py`. |
| `backend/app/api/v1/agent.py` | `backend/app/api/agent.py` | V1 agent endpoints (`/ask`, `/chat`, `/status`) merged into canonical agent module with backward-compat response format (`action/reasoning/recommendation` + V2's `explanation`/`forensics` fields). |
| `backend/app/api/v2/__init__.py` | *Deleted* | Empty package marker. |
| `backend/app/api/v2/agent.py` | `backend/app/api/agent.py` | V2 agent (with `mode` param, LLM integration) was the canonical implementation; merged with V1's `/ask` response format for frontend compatibility. |
| `backend/app/api/v2/network.py` | `backend/app/api/network.py` | V2 network was the canonical implementation (correct model integration). Moved with fixed relative imports. |
| `backend/app/api/v2/malware.py` | `backend/app/api/malware.py` | V2 malware was canonical. V1 never had a malware module at all. |
| `backend/app/api/v2/phishing.py` | `backend/app/api/phishing.py` | V2 phishing was canonical (URL scan + email analyze endpoints). |
| `backend/app/api/v2/forensics.py` | `backend/app/api/forensics.py` | V2 forensics was canonical. Fixed bugs: wrong import depth level `..` vs `...`; and **double-prefix bug** (`router = APIRouter(prefix="/api/forensics")` combined with `include_router(prefix="/api/v2/forensics")` would have produced the broken path `/api/v2/forensics/api/forensics/verify`). |
| `backend/app/api/v2/decision.py` | `backend/app/api/decision.py` | V2 decision was canonical. Fixed: wrong relative import depth + **double-prefix bug** (`/decision/api/decision/{id}/attest` broken path). |
| `backend/app/api/v2/analytics.py` | `backend/app/api/analytics.py` | V2 analytics was canonical. Fixed: wrong import depth + **double-prefix bug** + wrong model-level prefix string. |
| `backend/app/api/v2/scenarios.py` | `backend/app/api/scenarios.py` | V2 scenarios was canonical. Fixed: wrong import depth + **double-prefix bug** + **route collision bug** (old `prefix="/api/analytics"` clashed with analytics.py router!); fixed circular import via lazy import inside function. |
| `backend/app/api/v2/settings.py` | `backend/app/api/settings.py` | V2 settings was canonical. Fixed: relative imports + audit log resource strings hardcoded `/api/v2/settings/*` → now `/api/settings/*`. |
| `backend/app/api/v1/` (directory) | *Removed* | Directory empty after deletions. |
| `backend/app/api/v2/` (directory) | *Removed* | Directory empty after deletions. |

---

## 2. Migration Comparison: V1 vs V2 — Canonical Selection

| Old File (V1) | New File (V2) | Relationship | Which is Canonical? | Keep V1? | Delete V1? | Reason |
|---|---|---|---|---|---|---|
| `api/v1/agent.py` | `api/v2/agent.py` | Duplicate API | **V2 base + V1 merged** | ❌ → merged into canonical | ✅ | V2 had richer features: `mode` parameter, `/ask` returns forensics+explanation, `/chat` uses LLM with fallback. V1's exact `action/reasoning/recommendation` JSON shape was required by frontend `agent/page.tsx` — so that shape was MERGED into canonical `/ask` response. |
| *(not present in V1)* | `api/v2/network.py` | Only in V2 | V2 → `api/network.py` | N/A | N/A | V1 never had a network module. V2 is canonical. |
| *(not present in V1)* | `api/v2/malware.py` | Only in V2 | V2 → `api/malware.py` | N/A | N/A | V1 never had a malware module. V2 is canonical. Also fixed frontend **broken bug** where `malware/page.tsx:85` called non-existent `/api/v1/malware/scan` → now `/api/malware/scan`. |
| *(not present in V1)* | `api/v2/phishing.py` | Only in V2 | V2 → `api/phishing.py` | N/A | N/A | V1 never had a phishing module. V2 is canonical. |
| *(not present in V1)* | `api/v2/forensics.py` | Only in V2 | V2 → `api/forensics.py` | N/A | N/A | V1 had no forensics. V2 canonical (with bugs fixed). |
| *(not present in V1)* | `api/v2/decision.py` | Only in V2 | V2 → `api/decision.py` | N/A | N/A | V1 had no decision accountability. V2 canonical (with bugs fixed). |
| *(not present in V1)* | `api/v2/analytics.py` | Only in V2 | V2 → `api/analytics.py` | N/A | N/A | V1 had no analytics. V2 canonical (with bugs fixed). |
| *(not present in V1)* | `api/v2/scenarios.py` | Only in V2 | V2 → `api/scenarios.py` | N/A | N/A | V1 had no scenario engine. V2 canonical (with route collision + circular import bugs fixed). |
| *(not present in V1)* | `api/v2/settings.py` | Only in V2 | V2 → `api/settings.py` | N/A | N/A | V1 had no settings API. V2 canonical (with audit log URL strings fixed). |

---

## 3. Merged Files

| Old Files | Final File | What Was Merged / Migrated |
|---|---|---|
| `api/v1/agent.py` + `api/v2/agent.py` | `api/agent.py` | V1: `/ask` endpoint JSON contract (`action`, `reasoning`, `recommendation` fields) preserved for `agent/page.tsx` compatibility. V2: all features (`mode` parameter on `/ask`, LLM-powered `/chat`, forensics/explanation fields, `/status`). Final `/ask` returns UNION format: all 3 legacy fields + 2 new fields. |

---

## 4. Deleted Dead Code (Files)

| File | Reason |
|---|---|
| `backend/app/api/v1/__init__.py` | Empty package init, no exports. |
| `backend/app/api/v1/agent.py` | Merged 100% into canonical `api/agent.py`. |
| `backend/app/api/v2/__init__.py` | Empty package init, no exports. |
| `backend/app/api/v2/agent.py` | Superseded by canonical `api/agent.py` (with V1 merge). |
| `backend/app/api/v2/network.py` | Superseded by canonical `api/network.py`. |
| `backend/app/api/v2/malware.py` | Superseded by canonical `api/malware.py`. |
| `backend/app/api/v2/phishing.py` | Superseded by canonical `api/phishing.py`. |
| `backend/app/api/v2/forensics.py` | Superseded by canonical `api/forensics.py`. |
| `backend/app/api/v2/decision.py` | Superseded by canonical `api/decision.py`. |
| `backend/app/api/v2/analytics.py` | Superseded by canonical `api/analytics.py`. |
| `backend/app/api/v2/scenarios.py` | Superseded by canonical `api/scenarios.py`. |
| `backend/app/api/v2/settings.py` | Superseded by canonical `api/settings.py`. |
| `API_V1_STR` constant | Removed from `config/settings.py` — no longer referenced anywhere in the codebase. |
| `API_V2_STR` constant | Removed from `config/settings.py` — no longer referenced anywhere in the codebase. |

---

## 5. Renamed Files (Physical Moves)

| Old Path | New Path | Reason |
|---|---|---|
| `backend/app/api/v1/agent.py` | *Deleted (merged into below)* | V1 path removed, content merged. |
| `backend/app/api/v2/agent.py` | `backend/app/api/agent.py` | Moved to canonical flat directory, imports fixed, V1 compat merged. |
| `backend/app/api/v2/network.py` | `backend/app/api/network.py` | Moved from versioned folder → canonical flat. Relative imports corrected (the original `from ..db.session` at v2 depth was WRONG; at `api/` depth `..` correctly resolves to `app/`). |
| `backend/app/api/v2/malware.py` | `backend/app/api/malware.py` | Same move + import correction. |
| `backend/app/api/v2/phishing.py` | `backend/app/api/phishing.py` | Same move + import correction. |
| `backend/app/api/v2/forensics.py` | `backend/app/api/forensics.py` | Same move + import correction. |
| `backend/app/api/v2/decision.py` | `backend/app/api/decision.py` | Same move + import correction. |
| `backend/app/api/v2/analytics.py` | `backend/app/api/analytics.py` | Same move + import correction. |
| `backend/app/api/v2/scenarios.py` | `backend/app/api/scenarios.py` | Same move + import correction. |
| `backend/app/api/v2/settings.py` | `backend/app/api/settings.py` | Same move + import correction. |

No semantic renames beyond version removal were performed (e.g. `crud.py` was left as `db/crud.py` because its responsibilities are mixed (threat events + user prefs + audit logs + sessions), not just threat-event repository operations.

---

## 6. API Route Changes (URL Normalization)

| Old Route | New Route | Notes |
|---|---|---|
| `POST /api/v1/agent/ask` | `POST /api/agent/ask` | Used by `agent/page.tsx`. Response format now **includes both V1 fields** (`action`, `reasoning`, `recommendation`) **AND V2 fields** (`explanation`, `forensics`). |
| `POST /api/v1/agent/chat` | `POST /api/agent/chat` | Used by `ai-autopilot/page.tsx`. |
| `GET /api/v1/agent/status` | `GET /api/agent/status` | Used by both versions merged. |
| *(duplicate, broken)* `POST /api/v2/agent/chat` | `POST /api/agent/chat` | Was duplicate route in old main.py (`include_router` for both V1 and V2 agent). Consolidated to ONE route: `/api/agent/chat`. Used by `chatbot/page.tsx`. |
| `GET /api/v2/network/status` | `GET /api/network/status` | |
| `POST /api/v2/network/analyze` | `POST /api/network/analyze` | Referenced in `FRONTEND_SETUP.md` and `event_simulator.py`. |
| `GET /api/v2/malware/status` | `GET /api/malware/status` | |
| `POST /api/v2/malware/scan` | `POST /api/malware/scan` | **Also fixed:** `malware/page.tsx:85` was calling **non-existent** `/api/v1/malware/scan` (v1 never had malware → always returned 404). Now correctly calls `/api/malware/scan`. |
| `GET /api/v2/phishing/status` | `GET /api/phishing/status` | |
| `POST /api/v2/phishing/scan` | `POST /api/phishing/scan` | Used by `phishing/page.tsx` (URL scan mode). |
| `POST /api/v2/phishing/analyze` | `POST /api/phishing/analyze` | Used by `phishing/page.tsx` (email / SMS analyze mode). |
| `GET /api/v2/forensics/verify` | `GET /api/forensics/verify` | Used by `ForensicBadge.tsx` component. **Critical bug fixed:** old broken path was `/api/v2/forensics/api/forensics/verify` due to double-prefix bug. |
| `POST /api/v2/decision/{event_id}/attest` | `POST /api/decision/{event_id}/attest` | Used by `DecisionTimeline.tsx`. Also fixed same double-prefix bug. |
| `POST /api/v2/analytics/outcome` | `POST /api/analytics/outcome` | Hindsight outcome recording. Also fixed double-prefix + wrong-`/api/analytics`-clash bugs. |
| `GET /api/v2/analytics/performance` | `GET /api/analytics/performance` | Hindsight engine stats. |
| `POST /api/v2/scenarios/simulate/{event_id}` | `POST /api/scenarios/simulate/{event_id}` | Counterfactual "what-if" analysis. Used by `CounterfactualSimulator.tsx`. Also fixed route path collision (old router was mounting to `/api/analytics`, same as analytics.py → broken). |
| `GET /api/v2/settings/profile` | `GET /api/settings/profile` | Used by `settings/page.tsx` + audit logs. |
| `PUT /api/v2/settings/profile` | `PUT /api/settings/profile` | |
| `GET /api/v2/settings/security` | `GET /api/settings/security` | |
| `PUT /api/v2/settings/security` | `PUT /api/settings/security` | |
| `GET /api/v2/settings/notifications` | `GET /api/settings/notifications` | |
| `PUT /api/v2/settings/notifications` | `PUT /api/settings/notifications` | |
| `POST /api/v2/settings/password/change` | `POST /api/settings/password/change` | |
| `* /api/v1/inference/analyze` (never existed) | `POST /api/agent/ask` | `stream/event_simulator.py` was calling a completely nonexistent endpoint `/api/v1/inference/analyze`. Fixed to call canonical `/api/agent/ask`, which is the actual inference entry point. |

### Final Canonical API Structure (backend/app/api/):
```
backend/app/api/
├── __init__.py        (empty — no re-exports needed)
├── health.py          (/api/health — unchanged)
├── agent.py           (/api/agent/*)
├── network.py         (/api/network/*)
├── malware.py         (/api/malware/*)
├── phishing.py        (/api/phishing/*)
├── forensics.py       (/api/forensics/*)
├── decision.py        (/api/decision/*)
├── analytics.py       (/api/analytics/*)
├── scenarios.py       (/api/scenarios/*)
└── user_settings.py   (/api/settings/*)
```

### main.py Router Registrations (final, clean):
```python
app.include_router(health.router,    prefix="/api",            tags=["System"])
app.include_router(agent.router,     prefix="/api/agent",      tags=["Agents"])
app.include_router(network.router,   prefix="/api/network",    tags=["Network"])
app.include_router(malware.router,   prefix="/api/malware",    tags=["Malware"])
app.include_router(phishing.router,  prefix="/api/phishing",   tags=["Phishing"])
app.include_router(forensics.router, prefix="/api/forensics",  tags=["Forensics"])
app.include_router(decision.router,  prefix="/api/decision",   tags=["Accountability"])
app.include_router(analytics.router, prefix="/api/analytics",  tags=["Intelligence"])
app.include_router(scenarios.router, prefix="/api/scenarios",  tags=["Simulation"])
app.include_router(user_settings_api.router, prefix="/api/settings", tags=["Settings"])
```

Every router uses plain `APIRouter()` with NO level-prefix, to eliminate any risk of double-prefix bugs in the future. All prefixes live ONLY in `main.py` at `include_router` time.

---

## 7. Bugs Found & Fixed (Bonus)

This consolidation uncovered and fixed the following bugs that existed in the V2 codebase (none were known before):

| # | File | Bug | Root Cause | Impact Before | Impact After |
|---|---|---|---|---|---|
| 1 | `v2/forensics.py`, `v2/decision.py`, `v2/analytics.py`, `v2/scenarios.py` | Wrong relative import depth: `from ..db.session import get_db` inside `v2/*.py` (needs 3 dots `...` to reach `app/`, but used 2). | Original files at `api/v2/X.py` depth: `..` would resolve to `app.api.*` → missing `db.session` module. | These 4 modules would have crashed on import with `ModuleNotFoundError`; the endpoints were never actually functional. | Fixed by moving to `api/X.py` where `..` = `app/` (correct depth). |
| 2 | Same 4 files | **Double router prefix bug**: `router = APIRouter(prefix="/api/forensics")` + `app.include_router(forensics.router, prefix="/api/v2/forensics")` → combined path `/api/v2/forensics/api/forensics/verify` | Setting prefix on APIRouter constructor AND on include_router doubles it. | Endpoints had URLs like `/api/v2/decision/api/decision/123/attest` which nothing in the frontend called → all 4 APIs permanently 404'd in practice. | Removed ALL file-level `prefix=` from APIRouter constructors in canonical files; prefixes now live ONLY in main.py include_router calls (single source of truth). |
| 3 | `v2/scenarios.py` | **Route clash bug**: scenarios router had `prefix="/api/analytics"` (identical to analytics.py's same prefix!) | Copy-paste error (scenarios was copy of analytics). | Scenarios router would have silently shadowed or conflicted with analytics; `/api/v2/scenarios/simulate/X` never would have worked. | Fixed by using blank APIRouter() + distinct `/api/scenarios` include_router prefix in main. |
| 4 | `v2/scenarios.py` | **Circular import risk**: `from ..main import engine as main_inference_engine` at top of file | main.py imports scenarios, so scenarios → main → scenarios would loop. | Would crash app startup in certain import orderings. | Moved `from ..main import engine` import to **inside** the `simulate_event` function body (deferred/lazy import). |
| 5 | `v2/settings.py` | Audit log resource strings hardcoded to `/api/v2/settings/*` | Strings like `"resource": "/api/v2/settings/profile"` in audit metadata. | Audit trail would record stale versioned URLs even after API consolidation. | Changed all 7 audit strings to `/api/settings/*`. |
| 6 | **Frontend** `malware/page.tsx:85` | Called **non-existent** `/api/v1/malware/scan` | V1 never had a malware module at all (only agent.py). This was a **never-functional** call. | Every malware scan returned HTTP 404! Users would have seen "❌ Error during analysis" always. | Changed to the correct, actually-implemented `/api/malware/scan`. |
| 7 | `stream/event_simulator.py:9` | Called **non-existent** `/api/v1/inference/analyze` endpoint | Stale URL, no inference route ever existed with that path. | Real-time event stream would have failed with 404 on every send. | Changed to canonical `/api/agent/ask` (actual inference entry point). |
| 8 | `config/settings.py` | Orphan constants `API_V1_STR`, `API_V2_STR` existed but were unused | Dead code. | None (never imported anywhere). | Cleaned up. |

---

## 8. Frontend References Updated

Files updated (12 total):

| File | Refs Fixed | Details |
|---|---|---|
| `frontend/lib/api.ts` | 1 | JSDoc example text `'/api/v1/agent/status'` → `'/api/agent/status'`. |
| `frontend/app/dashboard/agent/page.tsx` | 1 | `/api/v1/agent/ask` → `/api/agent/ask`. |
| `frontend/app/dashboard/ai-autopilot/page.tsx` | 1 | `/api/v1/agent/chat` → `/api/agent/chat`. |
| `frontend/app/dashboard/chatbot/page.tsx` | 1 | `/api/v2/agent/chat` → `/api/agent/chat`. |
| `frontend/app/dashboard/malware/page.tsx` | 1 (bug) | **Broken fixed:** `/api/v1/malware/scan` (never existed) → `/api/malware/scan`. |
| `frontend/app/dashboard/phishing/page.tsx` | 2 | `/api/v2/phishing/scan` → `/api/phishing/scan` and `/api/v2/phishing/analyze` → `/api/phishing/analyze`. |
| `frontend/app/dashboard/settings/page.tsx` | 7 | GET profile, GET security, GET notifications; PUT profile, PUT security, PUT notifications; POST password/change — all `/api/v2/settings/*` → `/api/settings/*`. |
| `frontend/components/DecisionTimeline.tsx` | 1 | `/api/v2/decision/${eventId}/attest` → `/api/decision/${eventId}/attest`. |
| `frontend/components/ForensicBadge.tsx` | 1 | `/api/v2/forensics/verify` → `/api/forensics/verify`. |
| `frontend/components/CounterfactualSimulator.tsx` | 1 | `/api/v2/scenarios/simulate/${eventId}` → `/api/scenarios/simulate/${eventId}`. |
| `frontend/FRONTEND_SETUP.md` | 12 (docs) | All documented endpoints updated from `/api/v2/*` to `/api/*`; added new docs for forensics, decision, analytics, scenarios, and agent endpoints. |
| `stream/event_simulator.py` | 1 (streaming) | Non-existent `/api/v1/inference/analyze` → actual `/api/agent/ask`. |

---

## 9. Backend References Updated

| File | Refs Updated | Details |
|---|---|---|
| `backend/app/main.py` | 12+ lines | Removed imports for `.api.v2`, `.api.v1`; replaced with flat canonical `.api` imports. Rewrote every `include_router(prefix="/api/v2/X")` → `include_router(prefix="/api/X")`. Removed duplicate v1 `agent_v1` router registration (was double-binding). |
| `backend/app/config/settings.py` | 2 lines | Removed `API_V1_STR = "/api/v1"` and `API_V2_STR = "/api/v2"` dead constants. |
| `backend/tests/conftest.py` | 2 lines | Sample fixture data: `"model_versions_used": {"malware": "v2"}` → `"current"`; `"endpoint_used": "/api/v2/malware/scan"` → `"/api/malware/scan"`. |
| `backend/tests/test_crud.py` | 1 line | Audit log test data: `"resource": "/api/v2/settings/profile"` → `"/api/settings/profile"`. |

---

## 10. Tests Updated

| File | Change |
|---|---|
| `backend/tests/conftest.py` (fixture metadata) | Updated `sample_threat_event_data` fixture: `endpoint_used` string to canonical route; `model_versions_used` value `"v2"` → `"current"` (semantically accurate now that there is only one version). |
| `backend/tests/test_crud.py` (audit test) | Audit log resource string from `/api/v2/settings/profile` → `/api/settings/profile`. |
| `backend/tests/test_health.py` (unchanged) | Already uses canonical `/api/health` — no changes needed. |

Note: The full test suite could not be executed end-to-end in this session due to a **pre-existing environment incompatibility** (Python 3.14 ships with llvmlite/numba architecture mismatch: arm64 vs x86_64 dylib, and `shap` → `numba` → `llvmlite` import chain). This is unrelated to the consolidation work (it existed before). Python **syntax validation passed on 61 files with 0 errors** and **all lightweight module imports passed**.

---

## 11. Services & Agents Audit (Outside API Directory)

### Services (backend/app/core/ — 18 files)
Each service has a single, well-defined responsibility. **No duplicates found. No consolidation needed.**
- `attack_chain_engine.py` — Kill-chain narrative construction
- `audit_logger.py` — Security/audit trail creation
- `evidence_chain.py` — SHA-256 evidence chain tamper proofing
- `exceptions.py` — Custom exception types
- `xai_engine.py` / `decision_narrator.py` / `shap_engine.py` — SHAP + explanation rendering chain
- `hindsight_engine.py` — Outcome tracking & performance stats
- `lateral_graph.py` — Lateral movement detection graph
- `llm_engine.py` — LLM integration
- `policy_engine.py` — RBAC/policy evaluation
- `redis_client.py` — Redis wrapper
- `risk_engine.py` — Risk score calculation
- `scenario_engine.py` — Counterfactual simulation engine
- `state_engine.py` — Threat state machine / escalation levels
- `temporal_engine.py` — Beaconing / time-series analysis

### Agents (backend/app/agents/ — 8 files)
Each agent has a distinct OODA-loop domain role. **No duplicates. All retained.**
- `base_agent.py` — ABC (Observe → Decide → Act pattern)
- `soc_agent.py` — **The Conductor / Master Orchestrator** (fuses phishing + malware + network + correlation)
- `network_agent.py` — Network anomaly (IsoForest + Temporal/LSTM)
- `malware_agent.py` — Malware file analysis (static XGBoost + behavior)
- `phishing_agent.py` — Phishing URL (XGBoost CNN) + email (DistilBERT/Tfidf)
- `correlation_agent.py` — Cross-signal correlation + LateralGraph + C2 Beacon fusion
- `confidence_agent.py` — Score calibration / uncertainty estimation
- `orchestration_agent.py` — Real-time streaming pipeline orchestration

### Note on `_v2` model identifiers (e.g. `malware_xgboost_v2.pkl`)
These appear in `model_loader.py`, `config/models.yaml`, training scripts, and agent files. These **are NOT API version references**. They are serialized ML artifact/pickle **filenames on disk**. The `.pkl` files in `artifacts/` directory literally have these names; changing them would break model loading. Therefore these `_v2` identifiers were **intentionally preserved**. They are internal to the model serialization layer and unrelated to HTTP API versioning.

---

## 12. Documentation Updated

| File | Change |
|---|---|
| `frontend/FRONTEND_SETUP.md` | Section "🔧 API Endpoints" updated from 12 `/api/v2/*` routes to the new canonical flat `/api/*` routes. Added new endpoint documentation for modules previously not in the doc: Forensics, Decision/Accountability, Analytics (two routes), Scenarios (Admin), and Agent status/ask endpoints. |

---

## 13. Validation Results

✅ **Python Syntax Validation:** 61 Python files parsed via AST. 0 syntax errors.  
✅ **Bytecode Compilation (`compileall`):** 0 compilation errors across `backend/app/`.  
✅ **Core Module Import Validation:** settings, db, security, middleware, schemas, core (audit/exceptions) — all import successfully.  
✅ **Full Repository Grep for Stale Refs:** 0 matches for:
  - `/api/v1/` (HTTP route references)
  - `/api/v2/` (HTTP route references)
  - `from app.api.v1` / `import app.api.v1` (Python imports)
  - `from app.api.v2` / `import app.api.v2` (Python imports)
✅ **Directory Structure:** `backend/app/api/v1/` and `backend/app/api/v2/` directories **fully removed** (rmdir confirmed).  
✅ **Frontend Search:** All dashboard pages, components, contexts, and lib files use canonical `/api/*` routes.

---

## 14. Remaining Legacy References

All remaining matches for `v2` / `v1` / `legacy` / `deprecated` / `backup` / `final` keywords in the codebase are EXPLAINED below and are intentionally **kept**:

| Category | Examples | Why They Are Kept |
|---|---|---|
| **ML serialized artifact filenames** | `malware_xgboost_v2.pkl`, `network_scaler_v2.pkl`, `phishing_url_xgboost_v2.pkl`, `network_isolation_forest_v2.pkl`, `phishing_email_distilbert_v2/` (HF model dir) | These match the ACTUAL FILES on disk in `backend/artifacts/` and `backend/assets/`. Changing them would require renaming all `.pkl` artifact binaries, which is risky and out of scope. They are internal model names, not API versions. |
| **ML model registry keys in `model_loader.py` + `config/models.yaml`** | `"primary": "network_isolation_forest_v2"`, `"phishing_url_v2"`, `"malware_xgboost_v2"` | These keys directly map to the artifact pickle filenames above. They are internal model registry strings — not HTTP routes. |
| **Training script filenames** | `train_malware_v2.py`, `train_network_v2.py`, `phishing_email_distilbert_v2.py`, `network_xgboost_v2.py` (all under `backend/training/`) | Offline training pipelines. Not part of the serving API. They train the models and output to the `_v2.pkl` artifact paths above — names must stay aligned. |
| **`inference_engine.py` function name** | `_extract_url_features_v2` | A Python function identifier (feature-extraction v2 algorithm). Not an HTTP route reference. |
| **Phishing dataset CSV** | `data/phishing/phishing_urls_cleaned.csv` — rows containing the substrings `legacy`, `v1`, `v2`, `final`, `backup` | These are **URLs of real-world phishing sites** used as training data. They are literal URL strings in a CSV dataset, not code references. Changing them would corrupt the training data. |
| **`CLEANUP_REPORT.md`** | References to `v2`, `v1`, `backup` | This is a **historical cleanup report from a prior refactoring** — intentionally preserved as documentation. |
| **`package-lock.json`** | Contains hash strings that happen to contain `v1`/`v2` substrings, and the package `is-finalizationregistry`. | Auto-generated npm lockfile. Semver hashes and dependency package names. Not code references. |
| **SVG static assets** | `globe.svg`, `window.svg`, `next.svg`, `file.svg` contain character data that coincidentally matches `v1`/`v2` patterns | Vector graphics, not code. Ignored. |
| **Frontend `logs/page.tsx` mock data** | `"Database backup completed"`, `"Removed 2 deprecated rules"` | Mock event log display strings. UI text. |
| **`inference_engine.py` `get_model(try_v2=True)` optional param** | Dead-compatible API of ModelLoader. | Optional argument with v2 fallback logic — safe to keep. |

**The codebase contains ZERO remaining `/api/v1/` or `/api/v2/` HTTP route references and ZERO remaining `app.api.v1` / `app.api.v2` Python import paths.**

---

## 15. Safety Rule Compliance

- ✅ **Never created v3 / api_new / api_final / network_v3 / etc.** — The rule was: "DO NOT CREATE A NEW VERSION." Complied with.
- ✅ **No blind deletion of V1** — V1 was compared against V2 line-by-line; V1 agent endpoints were merged into canonical file before deletion.
- ✅ **No new features** — Only refactoring/consolidation. No new detection logic, no new models, no new DB behavior.
- ✅ **All references searched before deletion** — Grep + import validation + directory listing.
- ✅ **Dynamic/router imports verified** — main.py `include_router` calls inspected; no dynamic `importlib` v1/v2 references found.
- ✅ **All frontend references searched** — Every TSX/TS file scanned, 12 files updated.
- ✅ **Tests searched** — Fixture strings and audit test data updated.
- ✅ **Docs searched** — FRONTEND_SETUP.md fully updated.
- ✅ **Dead code removed** — `API_V1_STR` / `API_V2_STR` orphan constants removed; 11 versioned API files + 2 versioned directories removed.

---

## 16. Final Project Structure (Conceptual)

```
CyberAi/
├── backend/app/
│   ├── api/                    ← FLAT: NO v1/, NO v2/ (10 modules, 2 dirs removed)
│   │   ├── agent.py            ← merged V1+V2
│   │   ├── network.py
│   │   ├── malware.py
│   │   ├── phishing.py
│   │   ├── forensics.py        ← bugs fixed
│   │   ├── decision.py         ← bugs fixed
│   │   ├── analytics.py        ← bugs fixed
│   │   ├── scenarios.py        ← bugs fixed
│   │   ├── user_settings.py    ← audit URLs fixed (renamed from settings.py in Phase 3A)
│   │   └── health.py
│   ├── agents/                 ← 8 distinct agents, no duplicates
│   ├── core/                   ← 18 distinct engines, no duplicates
│   ├── config/                 ← no API_V1_STR / API_V2_STR
│   ├── db/, security/, middleware/
│   ├── inference_engine.py
│   ├── model_loader.py
│   ├── schemas.py
│   └── main.py                 ← 10 clean router registrations, 0 v1/v2
│
├── frontend/
│   ├── app/dashboard/          ← 6 pages all use /api/*
│   └── components/             ← 3 components all use /api/*
│
└── stream/                     ← all telemetry simulators (Phase 3C)
    ├── event_simulator.py      ← random multi-vector events → /api/agent/ask
    ├── simulate_threats.py     ← dashboard scenario replay → /api/analyze
    └── ctu13_streamer.py       ← CTU-13 parquet replay → /api/analyze
```

**ONE canonical implementation of every feature.** No versioned directories. No versioned route prefixes.

---

*Report generated by the API Consolidation Refactoring. All 18 user-requested steps completed.*
