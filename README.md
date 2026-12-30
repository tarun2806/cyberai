# CyberAI

**Multi-tenant, AI-assisted Security Operations Center (SOC) platform** unifying phishing detection, malware static-feature analysis, and network anomaly detection with canonical evidence tracking, incident correlation, MITRE ATT&CK enrichment, controlled SOAR workflows, and tamper-evident auditing.

## Key Capabilities
- **Multi-Module Threat Detection:** Fail-closed ML pipelines for **phishing** (URL & email), **malware** (alert-only static PE analysis), and **network anomaly** detection (`cicids_prod_78_v1`).
- **Canonical Evidence & Correlation:** Strongly typed `CanonicalEvidence` records persisted per tenant, correlated into incidents with attack-chain reconstruction and MITRE ATT&CK metadata.
- **Multi-Tenant Security:** Server-side Firebase Auth + RBAC + active tenant membership enforcement across REST APIs, database foreign keys (`ON DELETE RESTRICT`), and Redis-backed WebSocket rooms.
- **Controlled SOAR & Forensics:** Confirmation-gated response actions with idempotency keys and hash-chained forensic audit logs (`audit_logs`, `threat_events`).
- **Research Shadow Scoring:** Optional, disabled-by-default (`EMAIL_SHADOW_SCORING_ENABLED=false`), bounded-concurrency shadow scorer for candidate email model evaluation without affecting production verdicts.

## Architecture Overview

```mermaid
flowchart LR
    U["Analyst / Browser"] --> FE["Next.js 16 Frontend"]
    FE -->|REST + Bearer Token| API["FastAPI Backend"]
    FE -->|WSS /ws/threat-stream| WS["WebSocket Hub"]
    API --> AUTH["Firebase Auth + RBAC + Tenant Guard"]
    AUTH --> SOC["InferenceEngine + SOCAgent"]
    SOC --> ML["Verified ML Artifacts (27/27 SHA-256)"]
    SOC --> DB[("PostgreSQL 16 / SQLite")]
    API --> RD[("Redis 7 (Rate Limit + Pub/Sub)")]
    RD --> WS
```

## Technology Stack
- **Backend:** Python 3.12+ (FastAPI, SQLAlchemy, Alembic, Pydantic v2, scikit-learn, XGBoost, LightGBM)
- **Frontend:** Next.js 16.5 (App Router, Turbopack), React, TypeScript, Tailwind CSS, Vitest, Playwright
- **Data & Messaging:** PostgreSQL 16 (prod), SQLite (dev/tests), Redis 7
- **Auth & Observability:** Firebase Auth (incl. emulator), Prometheus metrics

## Project Structure
```text
├── backend/              # FastAPI app, agents, DB models, Alembic migrations, tests
├── frontend/             # Next.js 16 SOC dashboard, contexts, components, tests
├── artifacts/            # Production ML artifacts, manifest, and research candidates
├── data/                 # Datasets and dataset registry records
├── docs/                 # Canonical technical documentation (8 files)
└── .github/workflows/    # CI quality gate & PostgreSQL 16 migration check
```

## Quick Start

```bash
# Backend
cd backend && python3 -m pip install -r requirements.txt
DATABASE_URL=sqlite:///./data/cyberai.db alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (new terminal)
cd frontend && npm install
npm run dev
```

See [docs/DEVELOPMENT_GUIDE.md](docs/DEVELOPMENT_GUIDE.md) for environment variables, Redis, PostgreSQL, and Firebase setup.

## Testing

```bash
# Backend regression suite (disposable SQLite DB)
DATABASE_URL=sqlite:////tmp/cyberai_test.db python3 -m pytest backend/tests -q --no-cov

# Frontend checks
cd frontend && npx vitest run && npx tsc --noEmit && npm run build
```

## Documentation Index
- [Project Overview](docs/PROJECT_OVERVIEW.md) — Scope, capabilities, and feature status
- [Architecture](docs/ARCHITECTURE.md) — System design and Mermaid flow diagrams
- [Database Design](docs/DATABASE_DESIGN.md) — Schema, ER diagram, constraints, and migrations (`001`–`012`)
- [API Reference](docs/API_REFERENCE.md) — REST endpoints, WebSocket protocol, and auth rules
- [Security](docs/SECURITY.md) — Auth, tenant isolation, fail-closed ML, and auditing
- [Development Guide](docs/DEVELOPMENT_GUIDE.md) — Setup, env vars, migrations, and testing
- [AI Agent Context](docs/AI_AGENT_CONTEXT.md) — Canonical handoff & architectural guardrails
- [Roadmap](docs/ROADMAP.md) — Implemented, planned, blocked, and deferred capabilities

## Current Status & Known Limitations
- **Verified baseline:** `613` backend tests passed (`1` skipped), `6/6` frontend Vitest passed, `tsc --noEmit` clean, `17/17` Next.js pages built, `27/27` production artifact + `6/6` code-pinned SHA-256 hashes verified.
- **Database migration head:** `012_auditlog_tenant_fk` (Alembic verified on SQLite; live PostgreSQL 16 integration & backup/restore tests require a running Postgres 16 / Docker daemon).
- **Safe disabled operational paths:** `POST /api/malware/scan/async` returns HTTP `501` (pending durable Redis worker); keyed HMAC `ForensicLedger` awaits external signing-key provisioning.
- **Email model promotion blocked:** Production `phishing_email_logistic_v2.pkl` remains authoritative; candidate `tfidf_logreg_w12` runs only in optional disabled-by-default shadow mode pending real, timestamped `2023–2026` paired email validation data.
- **Malware detection is alert-only** by policy.
- **License:** No `LICENSE` file is currently present in the repository root.
