# CyberAI — Autonomous Multi-Agent AI SOC Platform

> **Full-stack, production-engineered Security Operations Center (SOC) platform** combining multi-domain Machine Learning threat detection, explainable AI (SHAP), MITRE ATT&CK mapping, incident correlation, human-in-the-loop SOAR orchestration, and real-time analytics dashboards.

[![Backend Tests](https://img.shields.io/badge/pytest-276%20passed%20%7C%203%20skipped-brightgreen)](#testing--verification)
[![Python](https://img.shields.io/badge/Python-3.14-blue)](#tech-stack)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)](#tech-stack)
[![Next.js](https://img.shields.io/badge/Next.js-16%20%7C%20React%2019-black)](#tech-stack)
[![Docker](https://img.shields.io/badge/Docker%20Compose-Production%20Ready-2496ED)](#quick-start)

---

## Executive Summary (For Recruiters & Reviewers)

CyberAI is an end-to-end cybersecurity platform engineered to mirror how modern enterprise SOC platforms work — from **raw dataset governance and ML training** to **real-time multi-agent inference, alert correlation, explainability, and controlled response workflows**.

**What makes this project stand out:**
- **Production-style architecture:** Multi-container orchestration (`PostgreSQL 16`, `Redis 7`, `Alembic`, `FastAPI` + `Gunicorn`/`Uvicorn`, `Next.js 16`, `Nginx` reverse proxy) with health probes, rate limiting, security headers, and Firebase Auth + RBAC.
- **Multi-domain ML detection engine:** Dedicated agents for **Network Anomaly Detection**, **Phishing URL & Email Detection**, **Malware PE Static Analysis**, **Zero-Day Anomaly Scoring**, **Authentication/Brute-Force Detection**, and **HTTP Attack Detection (SQLi/XSS)**.
- **Rigorous ML engineering & honesty:** Includes a complete dataset registry, SHA-256 artifact integrity verification (`artifacts_manifest.json`), cross-year generalization audits (`CICIDS2017 → CSE-CIC-IDS2018`, `EMBER 2017 → EMBER 2018`), shortcut-bias ablation (`is_https` in `PhiUSIIL`), leakage-controlled splits, and **fail-closed feature validation** that prevents silent zero-filling of missing telemetry.
- **Enterprise SOC features:** MITRE ATT&CK mapping, attack-chain correlation, lateral movement graph, forensic export, Prometheus metrics, WebSocket real-time updates, and human-in-the-loop SOAR playbooks.
- **Verified quality:** **276 passing automated backend tests** (`0` failures, `3` pre-existing skips) covering agents, security, deduplication, incident lifecycle, WebSockets, Docker/Compose, MITRE mapping, Prometheus metrics, and SOAR.

---

## System Architecture

```mermaid
flowchart LR
    U["SOC Analyst (Next.js 16 UI)"] -->|HTTP / WS| N["Nginx Reverse Proxy"]
    N --> API["FastAPI Backend\n(Auth + RBAC + Rate Limit)"]
    API --> IE["InferenceEngine & SOCAgent"]
    IE --> NET["NetworkAgent\n(Fail-Closed 78-Feat Validator)"]
    IE --> PH["PhishingAgent\n(URL + Email TF-IDF)"]
    IE --> MAL["MalwareAgent\n(EMBER 2,381-Dim PE)"]
    IE --> AUTH["Auth & HTTP Detectors\n+ Port Scan Detector"]
    NET & PH & MAL & AUTH --> FUSE["RiskEngine + CorrelationAgent\n+ MITRE ATT&CK Mapper"]
    FUSE --> XAI["XAI / SHAP Engine"]
    FUSE --> SOAR["Human-in-the-Loop SOAR\n+ PolicyEngine"]
    API <--> PG[("PostgreSQL 16\n(SQLAlchemy + Alembic)")]
    API <--> RD[("Redis 7\n(Event Bus + Temporal Cache)")]
```

---

## Core Capabilities

| Capability | Description |
|---|---|
| **Multi-Agent Detection** | Independent `PhishingAgent`, `MalwareAgent`, `NetworkAgent`, `AuthAgent`, `HTTPDetector`, and `PortScanDetector` orchestrated by `SOCAgent` |
| **Strict Fail-Closed Validation** | `network_feature_validator.py` (`cicids_prod_78_v1`, 100% test coverage) rejects missing, unexpected, null, boolean, string, or non-finite (`NaN`/`±inf`) features before model inference — no silent zero-filling |
| **Explainable AI (XAI)** | Feature-impact explanations (`xai_engine.py`, `shap_engine.py`) and decision narration (`decision_narrator.py`) |
| **Incident Intelligence** | Deduplication engine, attack-chain engine, temporal engine, lateral movement graph, forensic export, and full-text incident search |
| **Human-in-the-Loop SOAR** | Playbook definitions, policy engine, idempotent action execution, confirmation/cancellation flows, and transactional audit logging |
| **Security & Governance** | Firebase authentication, role-based access control (`viewer`/`analyst`), SHA-256 ML artifact integrity checking (`artifact_verifier.py`), rate limiting, and security headers |
| **Observability** | Prometheus metrics endpoint, structured audit logging, liveness/readiness health probes, and real-time WebSocket event streaming |

---

## Tech Stack

### Backend & API
- **Language & Framework:** Python 3.14, FastAPI, Uvicorn, Gunicorn, Pydantic v2, WebSockets
- **Database & Cache:** PostgreSQL 16 (`SQLAlchemy 2.0`, `Alembic`, `psycopg2-binary`), Redis 7
- **Security & Observability:** Firebase Admin SDK, custom RBAC middleware, rate limiting, security headers, Prometheus Client

### Machine Learning & Data Engineering
- **Core Libraries:** scikit-learn (`1.8.0`), LightGBM (`4.6.0`), XGBoost (`3.1.2`), SHAP, NumPy, Pandas, PyArrow, SciPy, Joblib
- **NLP & Deep Learning (available/experimental):** TF-IDF vectorization, NLTK, TensorFlow, PyTorch, Hugging Face Transformers
- **Datasets Audited & Organized:** `PhiUSIIL` (235k URLs), `urlset` (96k legacy URLs), `PhishingData` (11k UCI), `Enron-Spam` (33.7k emails), `Enron Raw` (517k unlabeled emails), `Tranco Top 1M`, `EMBER 2017 v2` (1.1M PE), `EMBER 2018 v2` (1.0M PE), `CICIDS2017` (2.31M flows), `CSE-CIC-IDS2018` (6.66M flows + raw CSV), `CTU-13` (10.60M flows)

### Frontend
- **Framework:** Next.js `16.0.7`, React `19.2.0`, TypeScript `5`
- **Styling & Visualization:** Tailwind CSS `3.4`, Framer Motion, Recharts, Lucide Icons
- **Client Integration:** Axios, Firebase Web SDK `12.6`

### Infrastructure & Testing
- **Deployment:** Docker, Docker Compose (`postgres`, `redis`, `migration`, `backend`, `frontend`, `nginx`), database backup/restore scripts (`scripts/`)
- **Testing:** `pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`

---

## Production Models vs. Research Candidates

CyberAI enforces a strict separation between **active production artifacts** (`artifacts/`) and **research training candidates** (`artifacts/training_candidates/`).

### Active Production Models (`backend/app/config/models.yaml`)
| Module | Primary Artifact | Details |
|---|---|---|
| **Network Anomaly** | `network_isolation_forest_2026_08_12.pkl` | 78-feature CICIDS contract; Test F1 = `0.6932`, Recall = `0.6353`, ROC-AUC = `0.7195` (`threshold=0.30`) |
| **Malware PE** | `malware_lightgbm_2026_08.pkl` | 2,381-dim EMBER-2018; Test F1 = `0.9449`, Recall = `0.9445`, ROC-AUC = `0.9886` |
| **Phishing URL** | `phishing_url_xgboost_v2.pkl` | 8 lexical URL features (`phishing_url_scaler_v2.pkl`) |
| **Phishing Email** | `phishing_email_logistic_v2.pkl` | Train-only TF-IDF (`max_features=5000`) |
| **Zero-Day Ensemble** | `zeroday_autoencoder.pkl` + `zeroday_isolation_forest_v2.pkl` | Weighted `0.7` AE / `0.3` IF on 78-feature contract |

### Key Research & Robustness Findings (Phases 2–3.5)
- **Phishing URL `is_https` shortcut audit:** Discovered `100%` (`94,341 / 94,341`) of `PhiUSIIL` legitimate URLs use `https://` while `99.99%` of `urlset_legacy_2013` URLs are scheme-less. Dropping `is_https` improved external `urlset13` AUC by **`+0.0773`** (`0.7015 → 0.7788` XGBoost), and `core8` LightGBM achieved the best external ranking (`AUC = 0.7914`) — though scheme-less URL calibration remains an explicit blocker.
- **Network cross-year shift audit:** `CICIDS2017` internal val hit `AUC = 1.0000`, yet pure cross-year `CSE-CIC-IDS2018` dropped to `F1 = 0.039` (`AUC = 0.7273`). Removing OS-dependent TCP window features (`Init Fwd/Bwd Win Bytes`) gained **`+0.0816` cross-year AUC**, and multi-year training reached **`AUC = 0.9736`, `F1@val1% = 0.8918`** (kept decoupled pending `77` vs. `78`-feature live telemetry alignment).
- **Malware PE temporal drift (0 SHA-256 overlap):** Resolved `50,000` benign overlapping hashes between EMBER 2017 and 2018 (`0` label flips). Strict `2017 → 2018` XGBoost with validation-selected threshold (`0.9028`) achieved **`AUC = 0.9583`, `FPR = 3.66%`, `Recall = 80.79%`, `F1 = 0.8760`** (recommended for human-review / alert-only, not auto-quarantine).
- **Fail-closed contract enforcement:** Implemented `backend/app/core/network_feature_validator.py` with `100%` coverage; Phase 3.5.1 verification documented downstream `None`-handling fixes needed in `soc_agent.py` and `api/network.py` before deploying.

---

## Testing & Verification

```bash
# Run full backend regression suite
python3 -m pytest backend/tests -q --no-cov
# Latest verified result: 276 passed, 3 skipped, 0 failed (5.49s)

# Run focused network feature-contract & model tests
python3 -m pytest backend/tests/test_network_feature_validation.py backend/tests/test_network_model.py -v
# Latest verified result: 36 passed, 0 failed (100% coverage on network_feature_validator.py)
```

---

## Quick Start

### Option 1: Docker Compose (Recommended)
```bash
docker compose up --build
```
Services started:
- **Frontend UI:** `http://localhost` (proxied via Nginx)
- **Backend API & Docs:** `http://localhost/api` (FastAPI container on port `8000`)
- **Health Probes:** `/api/health/liveness`
- **Database Migrations:** Automatically executed via Alembic container before backend startup

### Option 2: Local Development
```bash
# Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

---

## Repository Structure

```text
CyberAi/
├── backend/
│   ├── alembic/                 # Database schema migrations
│   ├── app/
│   │   ├── agents/              # SOCAgent, Network, Phishing, Malware, Auth, Correlation
│   │   ├── api/                 # FastAPI routers (health, network, phishing, malware, incident, forensics, metrics)
│   │   ├── config/              # models.yaml, system.yaml, thresholds.yaml, settings.py
│   │   ├── core/                # RiskEngine, XAI/SHAP, MITRE mapper, SOAR, network_feature_validator.py
│   │   ├── db/                  # SQLAlchemy models, CRUD, sessions, transactions
│   │   ├── middleware/          # Metrics, rate limiting, security headers
│   │   └── security/            # Firebase auth, RBAC, WebSocket auth
│   ├── tests/                   # 279 pytest tests (276 passing)
│   └── training/
│       ├── preprocessing/       # Reusable dataset profiling, cleaning, URL/email feature engineering
│       └── candidates/          # Reproducible Phase 3–3.2 training & ablation scripts
├── frontend/                    # Next.js 16 + React 19 + TypeScript SOC dashboard
├── artifacts/
│   ├── artifacts_manifest.json  # Trusted SHA-256 checksums for production models
│   ├── malware/ network/ phishing/ scalers/
│   └── training_candidates/     # Phase 3–3.5.1 metrics, manifests, ablation & verification reports
├── nginx/                       # Reverse proxy configuration
├── scripts/                     # Database backup & restore scripts
├── stream/                      # Threat & CTU-13 event simulators
├── reports/                     # Historical phase acceptance reports
└── docker-compose.yml           # Full multi-service production orchestration
```

---

## License & Notes

- Raw datasets (`data/`) and large research candidate `.joblib` binaries (`artifacts/training_candidates/**/*.joblib`) are excluded via `.gitignore`.
- Upstream datasets retain their respective licenses (e.g., MIT for `elastic/ember`; CIC academic datasets for CICIDS2017/CSE-CIC-IDS2018; CTU-13 Stratosphere Lab).
- Default simulation/development credentials in `docker-compose.yml` are for local demonstration only — override via environment variables in production.
