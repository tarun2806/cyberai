# CyberAI — Security Architecture & Controls

## 1. Authentication & Authorization
- **Firebase Auth Middleware** (`backend/app/security/firebase_auth.py`): mandatory in `MODE=live`; supports Firebase Auth Emulator for local/E2E testing.
- **Role-Based Access Control** (`backend/app/security/rbac.py`): enforces `viewer`, `analyst`, `admin`, and `owner` permissions across all REST routers.
- **Frontend Fail-Closed Auth:** `AuthContext` and `AuthGuard` reject unauthenticated access and clear tenant state/storage on logout (no auth-bypass tokens).

## 2. Multi-Tenant Isolation & IDOR Protection
- **Database Integrity:** Migration `007` adds `tenants` and `user_tenant_memberships`; migration `008` enforces `ON DELETE RESTRICT` foreign keys on `threat_events`, `incidents`, `incident_notes`, and `soar_actions`; migration `009` enforces `NOT NULL` `tenant_id` FK on `canonical_evidence`.
- **Legacy Endpoint Enforcement:** `backend/app/api/incident.py` enforces `_enforce_incident_tenant()` so cross-tenant reads on `/api/incidents/{id}` and `/events` return `403`.
- **WebSocket Isolation:** `/ws/threat-stream?tenant_id=<id>` validates active tenant membership via `ws_auth` and delivers events strictly within the tenant room (isolated via Redis Pub/Sub).
- **Shadow Scoring Isolation:** `POST /api/phishing/analyze` binds shadow observations strictly to `user.get("tenant_id")` (raw `X-Tenant-ID` header is ignored). `record_human_review()` rejects cross-tenant review attempts.

## 3. Fail-Closed ML & Canonical Evidence Controls
- **Network (`cicids_prod_78_v1`):** Strict 78-feature contract validator rejects missing/incompatible features instead of silent zero-filling.
- **Malware:** Missing/empty feature dicts return `invalid_input`; **alert-only policy** enforced in `PolicyEngine` (no automatic termination, quarantine, or deletion).
- **Phishing:** Missing/malformed URL or email returns `invalid_input` / `None` rather than fabricated `0.0` clean scores.
- **Canonical Evidence (`backend/app/core/canonical_evidence.py`):** Pydantic v2 `extra="forbid"`, timezone-aware timestamps, `[0.0, 1.0]` finite score validation preserving `None` vs valid `0.0`.
- **Confidence Calibration:** `ConfidenceAgent` never reports perfect agreement when zero or one signal is available.

## 4. Artifact Integrity & Tamper-Evident Auditing
- **Production ML Manifest:** `ModelLoader` verifies all `27/27` artifacts against `artifacts/artifacts_manifest.json` SHA-256 hashes.
- **Shadow Candidate Integrity:** `EmailShadowScoringService` enforces non-symlink allowlisted path checks and SHA-256 verification against `candidate_artifact_manifest.json` before `joblib.load()`.
- **Hash-Chained Audits:** `audit_logs` (`previous_hash`, `entry_hash`) and `threat_events` (`previous_hash`, `event_hash`) support forensic integrity checks via `/api/forensics`. Atomic `commit=False` semantics ensure evidence and audit rows roll back together.

## 5. Privacy, Secrets & Production Config Hardening
- **Production Config Gate (`Settings.validate_production_settings`):** In `ENVIRONMENT=production`, rejects default `SECRET_KEY`, localhost-only `CORS_ORIGINS`, SQLite, and `DEBUG=true`.
- **Shadow Privacy:** `event_ref` uses tenant-separated keyed **HMAC-SHA256** (`SECRET_KEY`); fails closed when secret is absent. No raw email bodies, headers, or PII are logged or stored.
- **HTTP Hardening:** `SecurityHeadersMiddleware` and Redis-backed `RateLimitMiddleware`.

## 6. Known Limitations
- CPython cannot forcibly kill a shadow worker thread stuck inside native C code (bounded `max_workers=2` and `max_inflight=8` cap blast radius).
- Shadow observations are stored in-memory per tenant (`deque(maxlen=1000)`).
- Production email model `phishing_email_logistic_v2.pkl` relies on a 41-token vocabulary pending real `2023–2026` paired evaluation data.
