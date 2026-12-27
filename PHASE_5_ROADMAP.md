# CYBERAI — PHASE 5 ROADMAP & STRATEGIC PRIORITIZATION
# OPERATIONAL ENHANCEMENTS, SOAR & OBSERVABILITY

**Date:** August 13, 2026  
**Author:** CyberAI Lead System Architect (Antigravity AI)  
**Status:** **AUDIT COMPLETE — READY FOR IMPLEMENTATION**  

---

## 1. Prioritized Roadmap

### P0 — Critical (Immediate SOC Value)
1. **Phase 5.1: MITRE ATT&CK Framework Mapping**
   - *Scope:* Enrich all detection vectors (`network`, `malware`, `phishing`, `auth`, `http`, `portscan`) and correlated `Incident` objects with explicit MITRE ATT&CK TTP IDs (e.g. T1059 Command & Scripting Interpreter, T1078 Valid Accounts, T1190 Exploit Public-Facing Application, T1110 Brute Force, T1498 Network DoS).
   - *Schema Change:* Add `mitre_tactics` and `mitre_techniques` JSON/String columns to `incidents` via Alembic migration `004_phase5_mitre`.
   - *UI Impact:* Display ATT&CK tactic badges and technique links in Next.js Incident Detail page.

2. **Phase 5.2: Prometheus Metrics & Observability Endpoint**
   - *Scope:* Implement `GET /api/metrics` exposing Prometheus-formatted operational metrics.
   - *Metrics Exposed:* Model inference latency histograms, threat detection counter by severity/category, incident creation counter, Redis Pub/Sub message throughput, DB connection pool active/idle gauges.
   - *Security:* Protected via RBAC / Viewer role or dedicated metrics token.

---

### P1 — High Value (SOC Automation & Analyst Productivity)
3. **Phase 5.3: SOAR Response Playbooks & Automated Containment Triggers**
   - *Scope:* Interactive response playbooks (e.g., Block Malicious IP, Revoke User Session, Quarantine Hash) executable by SOC analysts from Incident Detail UI.
   - *Audit Trail:* Record every playbook execution in `audit_logs` with analyst ID and timestamp.

4. **Phase 5.4: Advanced Incident Search, Multi-Field Filtering & Evidence Export**
   - *Scope:* Multi-field search endpoint (`/api/incidents/search`) supporting filtering by IP, severity, status, date range, assigned analyst, and MITRE technique.
   - *Export:* One-click evidence package export (JSON/CSV zip) for forensic audit.

---

### P2 — Useful (Detection Fine-Tuning)
5. **Phase 5.5: Dynamic Threshold Management & Model Performance Monitoring**
   - *Scope:* Configurable risk thresholds per asset tag and runtime false-positive logging.

---

### P3 — Deferred / Optional
6. **Phase 5.6: EDR Process Lineage Telemetry Ingestion**
   - *Scope:* Endpoint process tree parsing (PPID -> PID execution graphs). Deferred until endpoint agent stream is active.

---

### BLOCKED — Cannot Responsibly Implement Yet
- **Multi-Cloud IAM / CloudTrail Audit Log Parsing:** Blocked by lack of live cloud provider stream integrations in local development environment.

---

## 2. Strategic Audit Questions & Verdicts

### 2.1 Top 10 Highest-Value Gaps
1. MITRE ATT&CK TTP Mapping
2. Prometheus `/api/metrics` Endpoint
3. Automated SOAR Containment Playbooks
4. Advanced Multi-Field Incident Search & Filtering
5. Forensic Evidence Package Export (Zip/JSON)
6. Analyst Assignment & Status Change Audit Trail Enhancements
7. Dynamic Baseline Noise Suppression
8. Database Migration `004_phase5_mitre`
9. Model Performance & Inference Time Observability
10. Frontend MITRE Matrix Visualization Component

### 2.2 Capabilities That Should NOT Be Implemented
- **Synthetic Production Telemetry / Mock Generators:** Never generate fake alerts or random threat scores in production code.
- **Unbounded In-Memory Incident Caches:** All transient state must remain bounded in Redis or PostgreSQL.
- **Automatic Destructive Data Deletion:** Raw telemetry cleanup must be explicitly scheduled and backup-guarded.

### 2.3 Required Telemetry Additions Before Future Detection Work
- **Process Lineage Telemetry:** Parent PID, Process Name, Command Line Arguments, User Context.
- **DNS Telemetry:** Query Domain, Query Type, Resolved IP, Response Code.

### 2.4 Recommended Starting Point
- **Phase 5.1 (MITRE ATT&CK Mapping):** Delivers immediate operational value to SOC analysts with zero risk to existing Phase 3 detection logic or Phase 4 infrastructure.

### 2.5 Execution Dependency Order
```
Phase 5.1 (MITRE ATT&CK Mapping)
  └──> Phase 5.2 (Prometheus Metrics)
        └──> Phase 5.3 (SOAR Playbooks)
              └──> Phase 5.4 (Advanced Search & Evidence Export)
```

---

```
============================================================
PHASE 5 STATUS: AUDIT COMPLETE — READY FOR IMPLEMENTATION
============================================================
```
