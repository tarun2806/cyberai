# CYBERAI — PHASE 4B.3 HEALTH PROBES BASELINE AUDIT

**Date:** August 13, 2026  
**Auditor:** CyberAI System Infrastructure Auditor (Antigravity AI)  

---

## 1. Current Health Endpoint Analysis

Currently, `backend/app/api/health.py` provides a single `/api/health` endpoint:
- **DB Check:** Executes `SELECT 1` against PostgreSQL/SQLite.
- **Redis Check:** Checks `redis_mgr.is_alive()` and calls `redis_mgr.client.ping()`.
- **Model Check:** Instantiates `ModelLoader()` and checks model count.
- **Firebase Status:** Calls `get_firebase_status()`.

### Deficiencies of Current Endpoint as Kubernetes / Container Probes:
1. **Liveness Coupling:** `/api/health` performs database queries, Redis pings, and ML model instantiations. If Redis is temporarily restarting or DB connection pool is saturated, container orchestrators (Docker / Kubernetes) checking `/api/health` for liveness will interpret the 200/degraded status or timeout as a process failure and **restart the container process repeatedly**, compounding the outage.
2. **Missing HTTP 503:** `/api/health` returns HTTP 200 even when degraded (`"status": "degraded"`), preventing reverse proxies (Nginx / ALB) from withholding traffic from an unready worker instance.

---

## 2. Target Phase 4B.3 Specification

### Liveness Probe (`GET /api/health/liveness`):
- **HTTP Status:** 200 OK
- **Body:** `{"status": "alive"}`
- **Isolation:** Extremely fast; **zero** queries to DB, Redis, ML models, Firebase, or external network APIs.

### Readiness Probe (`GET /api/health/readiness`):
- **Healthy HTTP Status:** 200 OK `{"status": "ready", "checks": {"database": "ok", "redis": "ok"}}`
- **Unhealthy HTTP Status:** 503 Service Unavailable `{"status": "not_ready", "checks": {"database": "ok", "redis": "unavailable"}}`
- **Checks:** Lightweight DB query (`SELECT 1`) using pool, and lightweight Redis `PING`.
- **Security:** Zero stack traces, credentials, environment variables, or internal connection strings exposed.

### Backward Compatibility:
- Preserve existing `/api/health` endpoint unchanged for existing UI dashboards.
