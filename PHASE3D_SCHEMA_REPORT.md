# Phase 3D Schema Consolidation Report

**Scope:** Move scattered Pydantic request/response models into `app/schemas.py`. No `db/schemas.py`, no ML `v2` renames, no hash-chain extraction.

## Canonical Separation (unchanged)

```
app/schemas.py   = API contracts (Pydantic)
db/models.py     = SQLAlchemy database models
```

---

## Models Moved to `app/schemas.py`

| Model | Former Location |
|-------|-----------------|
| `ChatRequest` | `api/agent.py` |
| `AskRequest` | `api/agent.py` |
| `NetworkAnalyzeRequest` | `api/network.py` |
| `URLScanRequest` | `api/phishing.py` |
| `EmailAnalyzeRequest` | `api/phishing.py` |
| `ProfileUpdateRequest` | `api/user_settings.py` |
| `PasswordChangeRequest` | `api/user_settings.py` |
| `NotificationPreferencesRequest` | `api/user_settings.py` |
| `SecuritySettingsRequest` | `api/user_settings.py` |

**9 models consolidated.** Core analysis models (`AnalysisRequest`, `ThreatAnalysisResponse`, `NetworkEvent`, `PhishingEvent`) were already in `schemas.py`.

---

## API Import Updates

| File | Change |
|------|--------|
| `api/agent.py` | Import `ChatRequest`, `AskRequest` from `..schemas`; removed inline models |
| `api/network.py` | Import `NetworkAnalyzeRequest` from `..schemas`; removed inline model |
| `api/phishing.py` | Import `URLScanRequest`, `EmailAnalyzeRequest` from `..schemas`; removed inline models |
| `api/user_settings.py` | Import 4 settings models from `..schemas`; removed inline models |
| `api/malware.py` | Removed unused `BaseModel` import (uses `UploadFile`, no request body schema) |

---

## `schemas.py` Structure After 3D

```
Core analysis
  NetworkEvent, PhishingEvent, AnalysisRequest, ThreatAnalysisResponse

Agent API
  ChatRequest, AskRequest

Network API
  NetworkAnalyzeRequest

Phishing API
  URLScanRequest, EmailAnalyzeRequest

User Settings API
  ProfileUpdateRequest, PasswordChangeRequest,
  NotificationPreferencesRequest, SecuritySettingsRequest
```

---

## Unchanged (intentionally)

| Item | Notes |
|------|-------|
| HTTP routes / response shapes | No API behavior changes |
| `db/models.py` | SQLAlchemy models stay separate |
| `db/schemas.py` | Not created (per plan) |
| `frontend/lib/types/api.ts` | Frontend TS types remain; mirror backend contracts separately |
| ML `v2` artifact names | Untouched |
| Hash-chain extraction | Deferred (optional) |
| Inline dict responses in routers | Only *request* models were scattered; response dicts left as-is |

---

## Validation

| Check | Result |
|-------|--------|
| `python3 -m compileall app scripts tests` | **PASS** |
| All 13 schema classes import from `app.schemas` | **PASS** |
| `BaseModel` classes remaining in `app/api/` | **PASS** — zero |
| Full `from app.main import app` | Requires SHAP/llvmlite (pre-existing env issue) |

---

## Stage 3 Complete

| Phase | Status |
|-------|--------|
| 3A — Rename confusing files | ✅ |
| 3B — Singleton engine injection | ✅ |
| 3C — Consolidate simulators under `stream/` | ✅ |
| 3D — Consolidate Pydantic schemas | ✅ |

Next optional step: inspect hash-chain implementations (`audit_logger.py` vs `evidence_chain.py`) and decide whether a shared `hash_chain.py` extract is worth it.
