# CyberAI — API Reference

Derived from registered routers in `backend/app/main.py` and `backend/app/api/*.py`.

All protected endpoints require a valid **Firebase ID token** (`Authorization: Bearer <token>`) enforced by `FirebaseAuthMiddleware`, plus role-based access (`require_viewer`, `require_analyst`, or admin/owner checks). Tenant-scoped endpoints verify active membership in `user_tenant_memberships`.

## Core & System Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/health` (and probes under `health.router`) | Public / Probe | Liveness & readiness health checks |
| `GET` | `/api/metrics` | Metrics | Prometheus instrumentation output |
| `GET` | `/api/history` | `viewer` | Retrieve recent `threat_events` |
| `POST` | `/api/analyze` | `analyst` | Full SOC multi-module analysis (`AnalysisRequest` → `ThreatAnalysisResponse`) |

## Detection Modules

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/phishing/status` | `viewer` | Phishing module status |
| `POST` | `/api/phishing/scan` | `analyst` | Scan URL (`URLScanRequest`) |
| `POST` | `/api/phishing/analyze` | `analyst` | Analyze email content (`EmailAnalyzeRequest`); triggers optional non-blocking shadow hook only when `EMAIL_SHADOW_SCORING_ENABLED=true` |
| `POST` | `/api/malware/scan` | `analyst` | Static PE feature analysis (alert-only policy) |
| `POST` | `/api/network/analyze` | `analyst` | Network flow analysis (strict 78-feature CICIDS fail-closed contract) |
| `GET` | `/api/network/capture/interfaces` | `viewer` | Discover real OS network interfaces |
| `GET` | `/api/network/capture/capabilities` | `viewer` | Report Scapy availability & OS capture permissions |
| `GET` | `/api/network/capture/status` | `viewer` | Capture lifecycle state (`STOPPED`, `STARTING`, `RUNNING`, `STOPPING`, `ERROR`, `PERMISSION_DENIED`) |
| `GET` | `/api/network/capture/stats` | `viewer` | Tenant-scoped packet/flow/drop/rate counters |
| `GET` | `/api/network/capture/packets` | `viewer` | Recent metadata-only packet summaries (no payloads) |
| `GET` | `/api/network/capture/flows` | `viewer` | Aggregated bidirectional flow summaries |
| `GET` | `/api/network/capture/anomalies` | `viewer` | Behavioral anomaly detections (SYN scan, port scan, rate, diversity, burst) |
| `POST` | `/api/network/capture/start` | `analyst` | Start metadata-only capture on validated interface (never simulates on failure) |
| `POST` | `/api/network/capture/stop` | `analyst` | Stop active capture and release resources |

## Multi-Tenant & Canonical Evidence

| Router Prefix | File | Auth | Purpose |
|---|---|---|---|
| `/api/tenants` | `app/api/tenant.py` | Authenticated + membership | Workspace creation, listing, membership management, tenant-scoped incidents/logs |
| `/api/tenants/{tenant_id}/evidence` | `app/api/evidence.py` | Active tenant member | Persist & query `CanonicalEvidence` records (strict tenant isolation) |

## Incidents, Forensics, SOAR & Intelligence

| Prefix | File | Purpose |
|---|---|---|
| `/api/incidents` | `app/api/incident.py` | Incident listing, detail, assignment, status transitions, notes, MITRE enrichment, SOAR action triggers (tenant-enforced via `_enforce_incident_tenant()`) |
| `/api/forensics` | `app/api/forensics.py` | Hash-chain evidence integrity verification |
| `/api/decision` | `app/api/decision.py` | Analyst attestation & accountability |
| `/api/analytics` | `app/api/analytics.py` | Performance stats & hindsight outcomes (`decision_outcomes`) |
| `/api/agent` | `app/api/agent.py` | AI SOC assistant chat & structured queries |
| `/api/scenarios` | `app/api/scenarios.py` | Counterfactual what-if simulation (admin) |
| `/api/settings` | `app/api/user_settings.py` | User profile, security, and notification preferences |

## WebSocket Endpoint
- **`WS /ws/threat-stream`**
  - Requires authentication via `ws_auth` subprotocol/token.
  - When `?tenant_id=<id>` is supplied, enforces active membership in `user_tenant_memberships` and binds the socket strictly to that tenant's broadcast room (backed by Redis Pub/Sub).

## Standard Error Codes
- `401 Unauthorized` — Missing or invalid Firebase token.
- `403 Forbidden` — Insufficient role or cross-tenant access / IDOR attempt.
- `422 Unprocessable Entity` — Request schema / fail-closed validation failure.
- `429 Too Many Requests` — Rate limiter exceeded.
- `500 Internal Server Error` — Handled by `generic_exception_handler` (no stack traces leaked).
