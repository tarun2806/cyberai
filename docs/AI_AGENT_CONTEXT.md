# CyberAI — AI Coding Agent Context & Handoff

This is the single canonical handoff document for any AI coding agent continuing work on CyberAI. Always verify live repository state before making changes.

## 1. Project Identity & Stack
- **Repository:** `tarun2806/cyberai`
- **Purpose:** Multi-tenant AI-assisted SOC platform combining phishing, malware, and network anomaly detection with canonical evidence, incident correlation, MITRE ATT&CK, SOAR, and tamper-evident auditing.
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, Pydantic v2, scikit-learn / XGBoost / LightGBM, Firebase Admin SDK, Redis 7 (`backend/app/`).
- **Frontend:** Next.js 16.5.3 (App Router, Turbopack), React, TypeScript, Tailwind CSS, Vitest, Playwright (`frontend/`).
- **Database:** PostgreSQL 16 (prod, CI verified) / SQLite (dev & unit tests).

## 2. Current Verified State
- **Branch / HEAD:** `main` — round-1 audit remediation committed as `31d8937`; round-2 closure pass follows (see §8).
- **Alembic migration head:** `011_attestation_payload`.
- **Production artifacts:** `27/27` verified SHA-256 checksums in `artifacts/artifacts_manifest.json`.
- **Backend test baseline:** `576 passed, 4 skipped` after round-1 (`pytest backend/tests -q --no-cov`); EMBER probe timeout flake resolved.
- **Unified evaluation contract & runner:** `backend/app/core/evaluation_contract.py` (`EvaluationResult`, `evaluate_predictions()`, deterministic stratified bootstrap 95% CIs, duplicate/fingerprint tracking, `scaler_fingerprint`, `ALLOWED_SCORE_SEMANTICS`) integrated via read-only `backend/scripts/run_unified_evaluations.py` → `artifacts/training_candidates/unified_eval_report.json` (`REPRODUCIBLE=TRUE`, SHA-256 `d576839e0063b9c845649e269798f63d9af2f84e1c4bec2cad94adf9a96427e5`; tests: `test_evaluation_contract.py`, `test_unified_evaluation_pipeline.py`).
- **Frozen authorization gate manifest:** `artifacts/training_candidates/authorization_gates.json` (`FROZEN_AWAITING_EXTERNAL_AUTHORIZATION`; all 6 dataset tracks have every permission flag explicitly `false` until written maintainer/legal evidence is recorded).
- **Malware live PE inference:** Main Python `3.14.0` runtime stays fail-closed (`EXTRACTOR_UNAVAILABLE`); `GET /api/malware/status` reports honest `unavailable` capability and `POST /api/malware/scan` enforces bounded 100 MiB chunked reads. Isolated Python `3.11.18` `.venv-ember` has pinned official `elastic/ember` `0.1.0` (`d97a0b523de02f3fe5ea6089d080abacab6ee931`) + `lief 0.15.1` with verified EMBER v2 parity and real benign PE E2E (`t64.exe`). Evidence remains **`LIMITED_VALIDATION`** and threshold calibration **`BLOCKED`**: `BODMAS` inquiry draft staged (pending owner send), `SOREL-20M` official PDF read verbatim (**`WRITTEN_PERMISSION_REQUIRED`**), `EMBER2024` (**`LICENSING_UNVERIFIED`** + **`TECHNICALLY_INCOMPATIBLE`** EMBER v3 `2,568` dims), hardened validator `v1.1.0` (`external_malware_validator.py`), offline parity harness (`bodmas_feature_parity_harness.py`), and gated evaluation protocol (`bodmas_evaluation_protocol.md`) ready with **zero downloads performed**.
- **Network anomaly model:** Production `network_isolation_forest_2026_08_12` (78-feature scaler) retained; 77-feature supervised candidates remain rejected pending an untouched external dataset passing `network_external_validation_contract.json`.
- **Phishing models:** Email `BLK-8-001` remains **OPEN** (`phishing_email_logistic_v2.pkl` retained, `EMAIL_SHADOW_SCORING_ENABLED=false`). Core-8 URL LightGBM remains default (`core8_lgbm_v1`, `@0.69`); opt-in `PHISHING_URL_MODEL_VERSION=phreshphish_lex20_v1` additionally requires `PHISHING_URL_ALLOW_CANDIDATE_MODELS=1` (training candidates cannot bypass the frozen authorization gates via env config alone; `cand_phreshphish_lex20_lgbm.txt`, `@0.78`, SHA-256 verified, `AUC=0.9476` / `FPR=5.28%` on disjoint 2025 holdout) and rollback `legacy_v2` are supported.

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

## 7. Security/Correctness Audit Remediation (2026-12-30)
Full-stack audit findings were fixed and committed as `31d8937` (round 1); round-2 closure items are in §8.

- **`/api/analyze` HTTP 500 (P0):** `ThreatAnalysisResponse` fields (`threat_score`, `confidence`, `individual_scores` values) are now `Optional` so fail-closed `None` scores serialize instead of raising `ResponseValidationError`. Regression coverage added in `tests/test_security_audit_remediation.py`.
- **Decision attestation (P0):** `api/decision.py` now produces a real **HMAC-SHA256** signature (key from settings/env) over the canonical decision payload and **no longer mutates** `ThreatEvent` forensic fields (`threat_score`/`severity`) on `FALSE_POSITIVE` — evidence-chain integrity preserved.
- **Frontend authorization (P0):** added `firestore.rules` (deny-by-default; users can only `get` their own doc, `create` with `role=='user'`, `update` only whitelisted non-privileged fields via `diff().affectedKeys()`; `list`/`delete` denied) wired in `firebase.json`. Consequence: admin user-list/role edits now require Firebase console/Admin SDK — the admin page degrades to an empty list rather than allowing privilege escalation. Backend RBAC (`system.yaml` + tenant memberships) remains authoritative.
- **Fabricated "automated response" claims (P0):** `decision_narrator.py`, `llm_engine.py` fallback text, dashboard stats (`get_system_stats` honest metrics + dominant-signal classification, removed hardcoded "100% Blocked"), and `DecisionTimeline.tsx` (real `eventTimestamp` prop, removed `new Date()` fabrication) corrected — proposals are labeled as recommendations pending approval.
- **Orchestration severity mismatch (P1):** `severity_map` vocabulary aligned with emitted severities (`HIGH`/`MEDIUM`/`LOW`/`UNKNOWN`); temporal escalation no longer dead code.
- **Artifact trust (P1):** `models.yaml` documents core8 runtime default + `legacy_v2` rollback; code-pinned SHA-256 for core8 artifacts retained; silent downgrade to `legacy_v2` logs a warning.
- **Tests (P1):** `conftest.py` SHAP stub now opt-in (`CYBERAI_STUB_SHAP`), real SHAP used by default; `/api/analyze` HTTP tests added; EMBER probe timeouts raised (flaky env failure resolved).
- **Async/event-loop blocking (P1):** synchronous sklearn `predict_proba`/`decision_function`/`tfidf.transform` wrapped in `asyncio.to_thread` (`phishing_agent`, `malware_agent`, `network_agent`, `inference_engine`); `llm_engine` Gemini/OpenAI SDK calls wrapped in `asyncio.to_thread`; `network_agent.observe()` no longer stores an unawaited `get_sequence()` coroutine.
- **Rate limiter (P1):** `middleware/rate_limit.py` honors `X-Forwarded-For` only when the direct peer is in `TRUSTED_PROXY_IPS` env; fail-closed on Redis outage is intentional (documented).
- **Scenario engine (P1):** refuses simulation for event types it cannot faithfully reconstruct (malware/email degrade honestly instead of fabricating); `None`-safe score deltas; canned explanations removed.
- **Tenant/audit (P2):** `AuditLog.tenant_id` column added + Alembic migration `010_auditlog_tenant_id.py`; `/api/tenants/{id}/audit` filters by the column instead of scanning 400 rows of metadata JSON. Forensic hash chain remains intentionally global (single GENESIS chain) — documented, not "fixed".
- **StateEngine (P2):** Redis DEFCON/state keys are tenant-scoped; `inference_engine` passes `tenant_id`.
- **Misc (P2):** network secondary-model scaler resolution uses an explicit model→scaler map (string-replace heuristic removed); `zeroday_score` defaults `None` (not `0.0`) when ZD artifacts are absent; phishing `act()` uses the same threshold as `decide()` (0.69–0.70 band fixed); frontend PII moved from `localStorage` to `sessionStorage` in `AuthContext.tsx`.

**Verification:** `pytest backend/tests -q --no-cov` → **576 passed, 4 skipped, 0 failed**; `npx tsc --noEmit` clean; `npx vitest run` 6/6 passed.

## 8. Audit Round-2 Closure (2026-12-30)
Second-pass audit of `31d8937` findings — all addressed:

- **PostgreSQL migration CI:** `test_postgresql_tenant_migration.py` head assertions updated to the literal head revision (`011_attestation_payload`) — keep in sync when adding migrations.
- **Frontend admin RBAC:** unsupported client-side user management **explicitly disabled** — `getAllUsers`/`updateUserRole`/`updateUserStatus` removed from `lib/firebase.ts`; admin page rewritten to System Info + Configuration tabs only, with honest notice that role assignment is Firebase-console/backend-RBAC (`system.yaml`). Firestore `role` remains UI-gating only; backend RBAC is authoritative.
- **Attestation verification:** new `app/core/attestation.py` — dedicated `ATTESTATION_SECRET_KEY` (falls back to versioned HMAC-derived subkey of `SECRET_KEY` in dev), `ATTESTATION_KEY_VERSION`, `ATTESTATION_KEY_RING` JSON for rotation. Signed payload (incl. `key_version`, `algorithm`) persisted in new `threat_events.attestation_payload` column (migration `011_attestation_payload`). New endpoint `GET /api/decision/{id}/attestation/verify` independently recomputes the HMAC; `DecisionTimeline.tsx` shows **VERIFIED only after verify returns `valid: true`**, else UNVERIFIED.
- **`/api/analyze` HTTP regression:** real `TestClient` tests through the actual route — all-`None` fail-closed payload, partial-signal payload, and authz rejection (viewer/anonymous).
- **Blocking DB I/O:** `/api/analyze` hot path isolated — attack-chain reconstruction and the entire persistence/incident-correlation/evidence block now run via `asyncio.to_thread` (SQLite `check_same_thread=False` already set; Postgres psycopg is thread-safe per-session). All await-free DB-bound endpoints were converted from `async def` to `def` so FastAPI runs them in the threadpool (`incident`, `tenant`, `decision`, `analytics`, `evidence`, `user_settings`, `agent.get_status` — ~35 endpoints); remaining mixed async endpoints wrap their sync DB preliterals in `asyncio.to_thread` (`update_incident_status`, `assign_incident`, SOAR create/confirm/cancel, `create_tenant_soar_action`, `scenarios.simulate_event`, `forensics.verify_history`, `health` probes). `SOARService` internals still use sync SQLAlchemy inside awaited methods — low-frequency analyst actions; full fix is an async-SQLAlchemy/asyncpg migration (tracked as future work).
- **Network temporal history:** `NetworkAgent.decide()` now `await`s `temporal_engine.get_sequence()` and returns `feature_history` + `temporal_sequence_status: "COLLECTED"`. Sequence-based *scoring* (LSTM) remains inactive — documented, not claimed.
- **Explainability coverage:** new `tests/test_explainability_path.py` — real sklearn FAST-path explanations (tree + linear) and FORENSIC path that returns real SHAP values when available or explicit `SHAP_FAILED` (real `shap` cannot import on Python 3.14/llvmlite; conftest stub only applies when import fails).
- **Model-evaluation datasets:** `test_model_evaluation.py` previously skipped 3 tests on missing CSVs. `test_phishing_url_evaluation` now evaluates the production `core8_lgbm_v1` model on the held-out phiusiil `test` split (legacy `phishing_url_v2` scored F1=0.27/AUC=0.14 on modern data — deprecated, not gated). Malware eval CSVs are generated from EMBER 2018 JSONL via `.venv-ember/bin/python backend/scripts/_build_ember_eval_datasets.py` (patches ember 0.1.0's sklearn>=1.x `FeatureHasher` incompatibility): `ember_2018_eval20k_202608.csv` (two-class, feeds candidate-integrity test) and `ember_baseline_small.csv` (clean-only — the documented INVALID legacy baseline; the test now asserts that state instead of skipping). CSVs live under gitignored `data/`.
- **Tenant column review (deliberate, no auto-add):** `DecisionOutcome` is correctly scoped via `ThreatEvent.tenant_id` join (`record_outcome` enforces match, `get_performance_stats` filters by join) — denormalized column unnecessary. `UserPreference` is user-scoped by design (`user_id` UNIQUE; preferences are per-user across tenants). `UserSession` has no active writers outside `crud` helpers — unexercised infrastructure; revisit if session endpoints are built.
- **Test-isolation caveat (FIXED):** `RateLimitMiddleware` binds `RedisClient.get_instance()` when the middleware stack is first built (lazily, on the first HTTP request). Test files creating their own `TestClient(app)` without the conftest `client` fixture bypassed the Redis mock and could poison the session with the real (dead) Redis client → 429s. `conftest.py` now pre-builds `app.middleware_stack` while `RedisClient._instance` is temporarily the mock, making the binding deterministic for any test order/subset.
