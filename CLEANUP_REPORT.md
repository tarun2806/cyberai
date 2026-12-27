# CyberAI Code Cleanup Report

Date: 2026-08-09 (updated post Stage 3E)

## Goal

Reduce duplication and confusion without changing the core detection architecture. This cleanup is structural; production bug fixes are intentionally deferred.

## Removed generated / machine-local content

- Python virtual environment (`backend/venv/`)
- Next.js build output (`frontend/.next/`)
- Node dependencies (`frontend/node_modules/`)
- Git metadata (`frontend/.git/`)
- macOS metadata (`__MACOSX/`, `.DS_Store`)
- Python bytecode caches (`__pycache__/`, `*.pyc`)
- Local environment files containing machine configuration
- Firebase Admin credential JSON
- Empty `backend/simulate_threats.py`

## Removed duplicate / dead runtime code

The active runtime uses `InferenceEngine -> SOCAgent -> domain agents -> correlation/risk/policy/orchestration`.

The following old chain was not referenced by the active runtime after static dependency analysis:

- `backend/app/agents/agent_pipeline.py`
- `backend/app/agents/detection_agent.py`
- `backend/app/agents/risk_scoring_agent.py`
- `backend/app/agents/response_agent.py`

`InferenceEngine` had created `CyberaiAgentPipeline` but never called it. The unused import/instance was removed.

Also removed:

- `backend/app/core/anomaly_inference.py` — no source reference found.
- `frontend/components/PageTransition.tsx` — no source usage found.
- `frontend/lib/passwordUtils.ts` — no source usage found.
- root `package.json` and root `package-lock.json` — frontend owns the Node project and its lockfile.
- `backend/requirements_light.txt` — duplicate/incomplete dependency list; `requirements.txt` is the single backend dependency manifest.

## API version consolidation (pre–Stage 3A)

Removed versioned API directories and merged into flat canonical modules:

- `backend/app/api/v1/` — deleted (agent merged into `api/agent.py`)
- `backend/app/api/v2/` — deleted (all modules moved to flat `api/`)

All endpoints now live under `/api/*` with no `/api/v1` or `/api/v2` prefixes.

## Stage 3A renames

| Old Path | New Path |
|----------|----------|
| `backend/app/api/settings.py` | `backend/app/api/user_settings.py` |
| `backend/app/core/explain_engine.py` | `backend/app/core/xai_engine.py` |
| `backend/app/core/explanation_renderer.py` | `backend/app/core/decision_narrator.py` |
| `backend/app/core/audit.py` | `backend/app/core/audit_logger.py` |

HTTP routes unchanged: settings remain at `/api/settings/*`.

## Stage 3B deduplication

- Added `backend/app/dependencies.py` for singleton `InferenceEngine` injection.
- API routers share one engine instance via `get_inference_engine()`.
- Shared `TemporalEngine` between `InferenceEngine` and `NetworkAgent`.
- Removed duplicate `ExplainEngine` from `SOCAgent`.

## Stage 3C simulator consolidation

Moved simulators out of `backend/app/realtime/` to repo-root `stream/`:

- `stream/event_simulator.py` → `POST /api/agent/ask`
- `stream/simulate_threats.py` → `POST /api/analyze`
- `stream/ctu13_streamer.py` → `POST /api/analyze`

Removed `backend/app/realtime/` entirely.

## Stage 3D schema consolidation

Nine Pydantic request models moved into `backend/app/schemas.py` from scattered API modules. SQLAlchemy models remain in `db/models.py`.

## Reorganized (earlier cleanup)

### Runtime configuration

Moved `backend/app/core/config.py` → `backend/app/config/settings.py`.

### Zero-day training code

Moved training-only files out of runtime `core/`:

- `backend/training/zeroday/autoencoder_train.py`
- `backend/training/zeroday/zeroday_ensemble_v2.py`

## Model configuration cleanup

The model loader previously contained entries for artifacts that are not present in the project, including several `.h5` models. Those missing runtime mappings were removed.

Active network model priority uses artifacts that exist:

- primary: `network_isolation_forest_v2`
- secondary: `network_xgboost_v2`
- fallback: `network_lightgbm_v2`, `network_cicids`

All 21 runtime artifact paths in `model_loader.py` resolve to existing files.

## Current clean architecture

```text
CyberAi/
├── backend/
│   ├── app/
│   │   ├── api/                 # flat canonical API (no v1/v2)
│   │   │   ├── agent.py
│   │   │   ├── analytics.py
│   │   │   ├── decision.py
│   │   │   ├── forensics.py
│   │   │   ├── health.py
│   │   │   ├── malware.py
│   │   │   ├── network.py
│   │   │   ├── phishing.py
│   │   │   ├── scenarios.py
│   │   │   └── user_settings.py
│   │   ├── agents/              # active security agents
│   │   ├── config/              # settings + YAML configuration
│   │   ├── core/                # shared security/intelligence engines
│   │   ├── db/                  # models, sessions, CRUD
│   │   ├── middleware/
│   │   ├── security/
│   │   ├── dependencies.py      # InferenceEngine singleton
│   │   ├── inference_engine.py
│   │   ├── model_loader.py
│   │   ├── schemas.py           # canonical Pydantic API contracts
│   │   ├── websocket_manager.py
│   │   └── main.py
│   ├── training/
│   │   └── zeroday/
│   ├── preprocessing/
│   ├── scripts/
│   ├── tests/
│   └── alembic/
├── artifacts/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── contexts/
│   ├── hooks/
│   └── lib/
├── assets/
├── stream/                      # event_simulator, simulate_threats, ctu13_streamer
├── STAGE_3_FINAL_REPORT.md
└── START_BACKEND.sh
```

## Canonical API routes

```text
/api/health
/api/agent/*
/api/network/*
/api/malware/*
/api/phishing/*
/api/forensics/*
/api/decision/*
/api/analytics/*
/api/scenarios/*
/api/settings/*          # module: user_settings.py
/api/history
/api/analyze
/ws/threat-stream
```

## Validation (Stage 3E)

| Check | Result |
|-------|--------|
| Python compileall (app, training, preprocessing, scripts, tests, stream) | PASS |
| Import path resolution (Stage 3 renames) | PASS |
| Full runtime import (`app.main`) | FAIL — pre-existing SHAP/llvmlite env issue |
| API route structure | PASS |
| Legacy `/api/v1`, `/api/v2` in source | PASS (zero) |
| Frontend API references | PASS |
| TypeScript compilation | PASS |
| Next.js production build | FAIL — pre-existing Firebase config |
| pytest | FAIL — blocked by SHAP/llvmlite env issue |
| Model artifact consistency | PASS |

See `STAGE_3_FINAL_REPORT.md` for full validation details.

## Deliberately NOT fixed yet

This cleanup does not attempt to solve functional/security issues identified by the forensic audit, including:

- unauthenticated forensic verification endpoint
- unauthenticated analytics endpoint
- V2 persistence/DB-session issue
- Alembic schema mismatch
- mock dashboard data
- alert/notification delivery
- Firebase runtime configuration
- missing threat detectors
- test coverage
- production deployment configuration
- SHAP/llvmlite binary compatibility on this host

Those should be handled only after this cleaned structure is accepted.

## Cleanup principle going forward

Every responsibility should have one clear owner.

Before adding a new class, agent, engine, helper, API route or configuration key:

1. Search the existing codebase.
2. Identify the current owner.
3. Extend that owner if appropriate.
4. Create a new module only when the responsibility is genuinely different.

**Stage 3 structure is frozen.** Do not reintroduce versioned APIs, duplicate engines, duplicate schema locations, or duplicate simulators.
