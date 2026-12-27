# CYBERAI — PHASE 5.4 BASELINE AUDIT
# ADVANCED INCIDENT SEARCH, MULTI-FIELD FILTERING & FORENSIC EVIDENCE EXPORT

**Date:** August 13, 2026  
**Auditor:** CyberAI Lead Backend Engineer / Security Architect (Antigravity AI)  
**Status:** Read-only baseline captured. No source code modified during this audit.

---

## 1. Baseline System State

- **Phase 3 Baseline:** FROZEN and ACCEPTED (118 passed).
- **Phase 4 Baseline:** CONDITIONALLY ACCEPTED (200 passed, 1 skipped, Docker deferred).
- **Phase 5.1 Baseline:** ACCEPTED (215 passed, 1 skipped).
- **Phase 5.2 Baseline:** ACCEPTED (232 passed, 1 skipped).
- **Phase 5.3 Baseline:** CONDITIONALLY ACCEPTED (259 passed, 1 skipped).
- **Current Total Backend Baseline:** **259 passed, 1 skipped, 0 failures**.
- **Frontend Production Build:** PASSED (0 TypeScript errors; SOAR components ESLint-clean).
- **Alembic HEAD:** `005_phase5_soar (head)`.

---

## 2. Current Incident Schema (`backend/app/db/models.py`)

Table `incidents`:

| Column | Type | Indexed | Notes |
|---|---|---|---|
| `id` | Integer PK | ✅ | |
| `incident_id` | String, unique | ✅ | Human-readable, e.g. `INC-XXXXXXXX` |
| `created_at` / `updated_at` | DateTime | ✅ / ✅ | `updated_at` has `onupdate` |
| `first_seen` / `last_seen` | DateTime | ✅ / ✅ | Activity window |
| `status` | String | ✅ | OPEN, INVESTIGATING, CONTAINED, RESOLVED, CLOSED |
| `severity` | String | ✅ | LOW, MEDIUM, HIGH, CRITICAL |
| `aggregate_score` | Float | ✅ | 0.0–1.0 |
| `confidence` | Float | ❌ | 0.0–1.0 |
| `source_ip` | String | ✅ | |
| `user_id` | String | ✅ | |
| `assigned_to` | String | ✅ | Analyst email |
| `primary_threat_type` | String | ❌ | e.g. MALWARE, NETWORK, MULTI_VECTOR |
| `event_count` | Integer | ✅ | |
| `correlation_reason` / `summary` | Text | ❌ | |
| `evidence_hash` | String | ✅ | SHA-256 of incident evidence |
| `attack_chain` | JSON | ❌ | Phase 3D.4 kill-chain metadata |
| `attack_techniques` | JSON | ❌ | Phase 5.1 `{"tactics": [...], "techniques": [...]}` |

Composite indexes on `incidents`: `(source_ip, last_seen)`, `(user_id, last_seen)`, `(status, last_seen)`, `(assigned_to, last_seen)`.

Related tables:
- `threat_events` — linked via `incident_id`; includes `threat_type`, `source_ip`, `destination_ip`, `individual_scores`, `timestamp` (indexed).
- `incident_notes` — `incident_id` (indexed), `author`, `content`, `created_at`; composite `(incident_id, created_at)`.
- `audit_logs` — hash-chained (SHA-256) `previous_hash`/`entry_hash`; `action`, `user_id`, `user_email`, `resource`, `metadata_`, `timestamp`.
- `soar_actions` (Phase 5.3) — `action_id` unique, `incident_id` indexed, `idempotency_key` unique, composite `(incident_id, requested_at)`, `(playbook_id, status)`.

## 3. Searchable Fields (current)

Backend currently exposes `GET /api/incidents` with filters: `status`, `severity`, `assigned_to`, `threat_type`, `source_ip`, `time_start`, `time_end` (created_at window), `page`, `page_size`. Response shape `{"incidents": [...], "total", "page", "page_size", "total_pages"}`. **No** q, score-range, MITRE, vector, deterministic multi-sort, or created/updated-range support.

## 4. Existing Indexes

Covered in §2. Missing for Phase 5.4 patterns: no index on `primary_threat_type`, no dedicated composite for common search ordering (`created_at DESC, incident_id DESC`). `threat_events.destination_ip` is **not** indexed.

## 5. Current Pagination

Manual `offset/limit` with `page_size` clamped to 100 in `list_incidents`. Single sort `created_at DESC`. Non-deterministic for ties (no secondary key). No allowlist enforcement (sort is hardcoded server-side today, so safe).

## 6. Current RBAC Rules (`backend/app/security/rbac.py`)

- Roles: `admin`, `analyst`, `viewer`, `agent` with hierarchy (`admin` inherits analyst/viewer/agent; analyst inherits viewer).
- Dependencies: `require_viewer` (admin/analyst/viewer), `require_analyst` (admin/analyst), `require_admin`, `require_agent`.
- Incident read endpoints use `require_viewer`; mutations (status, assignment, notes) use `require_analyst`; SOAR mutations use `require_analyst` with an additional in-service role check.
- Unauthenticated → 401 via FirebaseAuthMiddleware; unauthorized role → 403.

## 7. Existing Event / Timeline APIs

- `GET /api/incidents/{id}/events` — ThreatEvents (limit 100).
- `GET /api/incidents/{id}/timeline` — incident creation, threat events, analyst notes (sorted chronologically). Does **not** include status/assignment changes or SOAR actions.
- `GET /api/incidents/{id}/notes` — analyst notes.
- `GET /api/incidents/{id}/related` — related incidents (Phase 3D.4).
- No dedicated audit-log endpoint for an incident exists.

## 8. Existing Audit Logging

`Auditor.log_event(event, metadata, db, extra)` writes a hash-chained `audit_logs` row via `create_audit_log` (SHA-256 chain, canonical JSON). SOAR writes `SOAR_ACTION_*` events with `action_id`, `incident_id`, etc. in `metadata_`. Incident lifecycle writes `incident_status_updated`, `incident_assigned`, `incident_note_added` with `resource="incident:{id}"`.

## 9. Existing Frontend Incident Filters

`frontend/app/dashboard/incidents/page.tsx` — status, severity, threat type, assigned-to dropdowns; all call backend `GET /api/incidents`. **No** q/search box, score range, date range, MITRE, vector, sorting, or URL-state persistence. Uses `Record<string, any>` params.

## 10. Current SOAR Action Model

Covered in §2 (`soar_actions`). Statuses: REQUESTED, CONFIRMED, RUNNING, SUCCEEDED, FAILED, CANCELLED, DRY_RUN, SIMULATED, NOT_CONNECTED. Idempotency via unique `idempotency_key`. Confirmation token flow. Metrics `cyberai_soar_*`.

## 11. Current Database Dialect Support

- **SQLite** (development, default `DATABASE_URL`) with WAL mode.
- **PostgreSQL** (production) with pooling.
- SQLAlchemy ORM everywhere; **no raw SQL in the codebase**. JSON columns queried only via ORM attribute access today (no JSON path filters yet).
- `json` column semantics differ across dialects → Phase 5.4 MITRE filtering must use a dialect-safe abstraction.

## 12. Phase 5.3 Baseline (exact)

- 27 tests in `backend/tests/test_phase53_soar.py`, all passing.
- `SOARService` in `backend/app/core/soar/service.py`; `PLAYBOOK_REGISTRY` with 4 playbooks.
- Migration `005_phase5_soar` applied; `alembic current` == `005_phase5_soar (head)`.
- Metrics: `cyberai_soar_actions_total{playbook_id,status}`, `cyberai_soar_action_duration_seconds{playbook_id}`, `cyberai_soar_action_errors_total{playbook_id}`.
- Frontend: ContainmentPanel, PlaybookActionCard, ActionHistory, ConfirmContainmentDialog (ESLint-clean).

## 13. Non-Regression Guarantees

- Phase 3 detection mathematics, ML models, RiskEngine weights, correlation formulas, and severity escalation are **FROZEN**.
- Phase 4 transaction/WS/rate-limit infrastructure **unchanged**.
- Phase 5.1 `mitre_mapper.py` remains the **only** MITRE mapping authority.
- Phase 5.2 `metrics.py` remains the **only** metrics registry (Phase 5.4 metrics appended to it).
- Phase 5.3 SOAR remains canonical; export must never trigger SOAR or mutate incidents.
- Docker remains DEFERRED/HIDDEN. No containers will be built or run.
- No fake/mock/dummy/hardcoded production data. No fabricated external integrations.
