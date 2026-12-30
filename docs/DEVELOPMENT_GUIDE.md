# CyberAI — Development Guide

## 1. Prerequisites
- **Python 3.12+** (tested locally on 3.14; CI uses 3.12)
- **Node.js 20+** and `npm`
- **Redis 7** (optional for basic unit tests; required for rate limiting and multi-worker WebSocket Pub/Sub)
- **PostgreSQL 16** (production & migration verification; SQLite works for local dev/tests)
- **Firebase CLI & Java** (optional, for local Auth Emulator E2E)

## 2. Installation

```bash
# Backend
cd backend
python3 -m pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

## 3. Environment Variables

Configure backend settings via environment variables or `backend/.env` (see `backend/app/config/settings.py`):
- `ENVIRONMENT` (`development` | `production`)
- `MODE` (`live` | `demo` | `simulation`)
- `DATABASE_URL` (`sqlite:///./data/cyberai.db` for dev; PostgreSQL URL for prod)
- `SECRET_KEY` (must be changed from default in `production`)
- `CORS_ORIGINS` (JSON list of allowed origins)
- `FIREBASE_CREDENTIALS_PATH` (or `FIREBASE_AUTH_EMULATOR_HOST=127.0.0.1:9099` + `FIREBASE_PROJECT_ID=demo-cyberai`)
- `VERIFY_ARTIFACTS=true`
- **Optional email shadow scoring (default disabled):**
  - `EMAIL_SHADOW_SCORING_ENABLED=false`
  - `EMAIL_SHADOW_MODEL_VERSION=tfidf_logreg_w12_meajor_v1`
  - `EMAIL_SHADOW_THRESHOLD=0.5`
  - `EMAIL_SHADOW_TIMEOUT_MS=250.0`
  - `EMAIL_SHADOW_MAX_WORKERS=2`
  - `EMAIL_SHADOW_MAX_INFLIGHT=8`
  - `EMAIL_SHADOW_MAX_RECORDS_PER_TENANT=1000`

### Optional Live Network Packet Capture Permissions
Live capture (`backend/app/services/network_capture/`) is metadata-only, disabled until explicitly started by an analyst, and uses **Scapy** (`pip install scapy`). It never silently falls back to simulation.
- **macOS (non-root):** grant read access to `/dev/bpf*` (e.g., Wireshark ChmodBPF or `sudo chmod o+r /dev/bpf*`).
- **Linux (non-root):** `sudo setcap cap_net_raw,cap_net_admin=eip $(which python3)`.

Configure frontend via `frontend/.env.local`:
- `NEXT_PUBLIC_API_URL` (e.g., `http://localhost:8000`)
- `NEXT_PUBLIC_FIREBASE_API_KEY`
- `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN`
- `NEXT_PUBLIC_FIREBASE_PROJECT_ID`
- `NEXT_PUBLIC_FIREBASE_AUTH_EMULATOR_HOST` (emulator only)

## 4. Database Migrations

```bash
cd backend
DATABASE_URL=sqlite:///./data/cyberai.db alembic upgrade head
```

Current migration head: `012_auditlog_tenant_fk`.

## 4.1 Deployment & Backup/Restore (Baseline)
- **Containers:** `Dockerfile.backend`, `frontend/Dockerfile`, and `docker-compose.yml` (PostgreSQL 16, Redis 7, FastAPI, Next.js — internal bridge network, no public DB/Redis ports, required env vars with no hardcoded secrets).
- **PostgreSQL driver:** `psycopg2-binary>=2.9.0` is the standardized driver across `backend/requirements.txt`, `docker-compose.yml`, and `.github/workflows/postgresql-migration-check.yml`.
- **Startup script:** `./START_BACKEND.sh` runs `127.0.0.1 --reload` in development and multi-worker `--no-server-header` (no reload) when `ENVIRONMENT=production`.
- **Backup & Restore (PostgreSQL custom archive format):**
  - Backup: `./scripts/backup_database.sh` (`pg_dump --format=custom --no-owner --no-acl`).
  - Restore: `./scripts/restore_database.sh <backup.dump> --confirm-destructive-restore` (refuses destructive `--clean --if-exists` without explicit flag; production `cyberai` target requires `--force-production-overwrite`).
- **Operational blockers (safe disabled defaults):**
  - `POST /api/malware/scan/async` returns HTTP `501` until a durable Redis-backed worker process is deployed.
  - `backend/app/core/forensic_ledger.py` (keyed HMAC-SHA256) remains unwired until external signing keys (`FORENSIC_HMAC_KEYS` / `FORENSIC_HMAC_ACTIVE_KEY_VERSION`) and a dual-verification migration are provisioned.
  - TLS / reverse-proxy termination is not yet bundled in Compose.

## 5. Running Locally

```bash
# 1. Start Redis (optional via Docker)
docker run -d --name cyberai-redis -p 127.0.0.1:6379:6379 redis:7-alpine

# 2. Start Backend API
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 3. Start Frontend Dev Server
cd frontend
npm run dev
```

## 6. Testing & Verification

```bash
# Full backend regression (disposable SQLite DB)
DATABASE_URL=sqlite:////tmp/cyberai_test.db python3 -m pytest backend/tests -q --no-cov

# Email shadow scoring & candidate pipeline tests
DATABASE_URL=sqlite:////tmp/cyberai_shadow.db python3 -m pytest \
  backend/tests/test_email_shadow_service.py \
  backend/tests/test_email_candidate_pipeline.py -q --no-cov

# Frontend unit tests, TypeScript & production build
cd frontend
npx vitest run
npx tsc --noEmit
npm run build
```

## 7. Production Build & Checks
- Confirm `ENVIRONMENT=production`, PostgreSQL `DATABASE_URL`, strong `SECRET_KEY`, non-localhost `CORS_ORIGINS`, and `DEBUG=false`.
- Keep `VERIFY_ARTIFACTS=true` and verify all `27/27` SHA-256 hashes in `artifacts/artifacts_manifest.json`.
- Keep `EMAIL_SHADOW_SCORING_ENABLED=false` unless explicitly running observational shadow evaluation.
