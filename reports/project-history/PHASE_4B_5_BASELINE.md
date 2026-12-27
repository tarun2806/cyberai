# CYBERAI — PHASE 4B.5 STORAGE & BACKUP BASELINE AUDIT

**Date:** August 13, 2026  
**Auditor:** CyberAI Lead Infrastructure Auditor (Antigravity AI)  

---

## 1. Current Storage & State Inventory

| Data Store | Type | Content / Keys | Persistence | Lifecycle / Policy |
|:---|:---|:---|:---:|:---|
| **PostgreSQL** | Relational Database | `threat_events`, `incidents`, `incident_notes`, `audit_logs`, `user_settings` | `postgres_data` volume | Permanent storage for incidents, audit logs, and settings. Configurable retention for raw telemetry. |
| **Redis** | In-Memory Cache & Bus | Sliding window rate limits, temporal IP features, port scan tracking, Pub/Sub channel | `redis_data` volume | Ephemeral transient state. Keys use bounded TTL (60s - 86400s). |
| **ML Artifacts** | Binary Files | ONNX models, XGBoost weights, LightGBM models, Scaler pkl files | `./artifacts` mount | Read-only external host mount (`:ro`). Verified via SHA-256 manifest. |
| **App Logs** | Text Files | System execution logs, audit trail | `/app/logs` directory | Streamed to stdout/stderr for container log aggregators. |

---

## 2. Backup & Retention Requirements

1. **PostgreSQL Automated Dump:** Script `scripts/backup_database.sh` executing `pg_dump` with compressed timestamped archives (`cyberai_backup_YYYYMMDD_HHMMSS.sql.gz`) and configurable retention pruning.
2. **Safe Restore:** Script `scripts/restore_database.sh` enabling database restoration into an isolated database instance without touching live active production data.
3. **Bounded Redis TTL:** Verification that all transient keys set in Redis include explicit TTLs (e.g. rate limit keys expire in 86400s, Pub/Sub cache entries expire in 30s).
4. **Data Category Protection:** Incident management records (`incidents`, `incident_notes`) and audit trails (`audit_logs`) are protected as legal evidence and separated from raw telemetry retention policies.
