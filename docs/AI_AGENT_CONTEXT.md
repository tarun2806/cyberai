# CyberAI — AI Coding Agent Context & Handoff

This is the single canonical handoff document for any AI coding agent continuing work on CyberAI. Always verify live repository state before making changes.

## 1. Project Identity & Stack
- **Repository:** `tarun2806/cyberai`
- **Purpose:** Multi-tenant AI-assisted SOC platform combining phishing, malware, and network anomaly detection with canonical evidence, incident correlation, MITRE ATT&CK, SOAR, and tamper-evident auditing.
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, Pydantic v2, scikit-learn / XGBoost / LightGBM, Firebase Admin SDK, Redis 7 (`backend/app/`).
- **Frontend:** Next.js 16.5.3 (App Router, Turbopack), React, TypeScript, Tailwind CSS, Vitest, Playwright (`frontend/`).
- **Database:** PostgreSQL 16 (prod, CI verified) / SQLite (dev & unit tests).

## 2. Current Verified State
- **Branch / HEAD:** `main` at `9de760c` (plus uncommitted research/shadow-scoring/doc changes in working tree).
- **Alembic migration head:** `009_phase72_canonical_evidence`.
- **Production artifacts:** `27/27` verified SHA-256 checksums in `artifacts/artifacts_manifest.json`.
- **Backend test baseline:** `38` responsibility-named `backend/tests/test_*.py` files (zero `test_phase*.py` files); `405 passed, 4 skipped, 0 failed` (`pytest backend/tests -q --no-cov`).
- **Frontend baseline:** Vitest `6/6` passed, `npx tsc --noEmit` exit `0`, `next build` `17/17` static pages.
- **Email shadow scoring:** Implemented in `backend/app/services/email_shadow_service.py` with status `SHADOW_READY_WITH_LIMITATIONS` (`EMAIL_SHADOW_SCORING_ENABLED=false` by default).

## 3. Core Architecture Map
- `backend/app/main.py` — App setup, middleware stack, 14 API routers, `/ws/threat-stream`.
- `backend/app/inference_engine.py` — Multi-agent orchestration & model escalation.
- `backend/app/agents/` — `phishing_agent.py`, `malware_agent.py`, `network_agent.py`, `soc_agent.py`, `confidence_agent.py`.
- `backend/app/core/` — `canonical_evidence.py`, `evidence_service.py`, `incident_manager.py`, `deduplication_engine.py`, `audit_logger.py`, `redis_client.py`, `soar/`.
- `backend/app/security/` — `firebase_auth.py`, `rbac.py`, `tenant_context.py`, `ws_auth.py`.
- `backend/app/services/email_shadow_service.py` — Isolated, bounded-concurrency shadow scorer for `tfidf_logreg_w12`.
- `backend/app/db/models.py` — 12 SQLAlchemy models (`tenants`, `user_tenant_memberships`, `threat_events`, `decision_outcomes`, `user_preferences`, `audit_logs`, `user_sessions`, `attack_chains`, `incidents`, `incident_notes`, `soar_actions`, `canonical_evidence`).
- `frontend/contexts/` — `AuthContext.tsx`, `TenantContext.tsx`, `SocketContext.tsx`.

## 4. Non-Negotiable Architectural Decisions
1. **Production email model remains authoritative:** `phishing_email_logistic_v2.pkl` must NOT be replaced without real, timestamped, consented `2023–2026` paired ham/phishing validation data.
2. **Research candidates stay isolated:** `tfidf_logreg_w12` lives under `artifacts/training_candidates/email_phase/models/` and runs only in optional observational shadow mode (`EMAIL_SHADOW_SCORING_ENABLED=false`).
3. **Malware remains alert-only:** Never enable automatic malware termination, quarantine, or deletion in `PolicyEngine`.
4. **Fail-closed ML everywhere:** Missing/invalid inputs must produce `INVALID_INPUT` / `None`, never fabricated `0.0` clean scores.
5. **Server-side tenant isolation:** Never trust unvalidated client-supplied tenant headers when persisting or authorizing; use authenticated membership context.
6. **Canonical evidence ownership:** `canonical_evidence.tenant_id` is `NOT NULL` with `ON DELETE RESTRICT` FK to `tenants.id`.
7. **Artifact manifest integrity:** Do not modify `artifacts/artifacts_manifest.json` or production `.pkl` files without explicit approval and qualification.
8. **Git discipline:** Do **not** commit or push unless explicitly instructed by the project owner.

## 5. Rules for Future Agents
- Inspect existing code before editing; avoid unnecessary rewrites or duplicate abstractions.
- Preserve API backward compatibility and existing tenant boundaries.
- Always run tests with a disposable SQLite DB (`DATABASE_URL=sqlite:////tmp/...`).
- On macOS sandboxes, Node/Vitest/`tsc` may hit `SecItemCopyMatching failed -50` (exit `139`); re-run unsandboxed if needed.
- Add tests for every security- or tenant-sensitive change.
- Never claim a feature or metric is verified without actual command output.
- Do not add new phase-numbered Markdown report directories at root; update canonical `docs/` files instead.

## 6. Pending / Research-Blocked Items
- Acquiring real, licensed, timestamped `2023–2026` legitimate + phishing email data for modern email model qualification.
- Optional persistent storage for shadow-scoring observations if shadow mode moves beyond in-memory trials.
- Pre-warming `EmailShadowScoringService` at startup (avoids ~`3.5 s` first-call cold load when enabled).
- Cleaning up two minor `.get(..., 0)` fallback defaults in `inference_engine.py:264` and `api/phishing.py:106`.
