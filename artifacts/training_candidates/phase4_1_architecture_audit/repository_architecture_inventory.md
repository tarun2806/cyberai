# CyberAI — Phase 4.1 Repository & Architecture Inventory

- **Mode:** READ-ONLY audit (no code, schema, model, or dataset modified).
- **Mounted FastAPI Routers (`backend/app/main.py:131-143`):** `health`, `metrics`, `agent`, `network`, `malware`, `phishing`, `forensics`, `decision`, `analytics`, `scenarios`, `user_settings`, `incident`, plus `/api/history`, `/api/analyze`, and WebSocket `/ws/threat-stream`.
- **Middleware Stack:** `CORSMiddleware`, `SecurityHeadersMiddleware`, `PrometheusMetricsMiddleware`, `RateLimitMiddleware`, `FirebaseAuthMiddleware`.
- **Database Models (`backend/app/db/models.py` — 9 tables):** `ThreatEvent`, `DecisionOutcome`, `UserPreference`, `AuditLog`, `UserSession`, `AttackChain`, `Incident`, `IncidentNote`, `SOARAction`.
- **Background Workers / Queues:** **None** (no Celery/RQ/Kafka/RabbitMQ). Only async background loop is Redis Pub/Sub WebSocket listener (`backend/app/websocket_manager.py:219`).
- **Frontend (`frontend/app/dashboard/`):** Dashboard, `admin`, `agent`, `ai-autopilot`, `chatbot`, `incidents`, `incidents/[incidentId]`, `logs`, `malware`, `network`, `phishing`, `settings`, plus `/login`.

## Runtime Status Classification
| Component | Status |
|---|---|
| `NetworkAgent` fail-closed 78-feat validator (`network_feature_validator.py`) | Implemented & verified |
| `SOCAgent` partial/insufficient evidence propagation + `ConfidenceAgent` | Implemented & verified |
| `RiskEngine` availability-aware renormalization | Implemented & verified |
| `MalwareAgent` & `PhishingAgent` fail-closed input validation | **Missing** (still default to `0.0` / `CLEAN` or zero-fill) |
| Multi-tenant DB isolation (`tenant_id` / `organization_id`) | **Missing** |
| Async event queue / correlation worker | **Missing** |
