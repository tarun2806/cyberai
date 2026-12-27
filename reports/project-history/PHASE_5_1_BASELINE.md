# CYBERAI — PHASE 5.1 BASELINE AUDIT
# MITRE ATT&CK FRAMEWORK MAPPING BASELINE

**Date:** August 13, 2026  
**Auditor:** CyberAI System Architecture Auditor (Antigravity AI)  

---

## 1. Current Architecture Inspection

- **Incident Model (`backend/app/db/models.py`):** `Incident` represents grouped ThreatEvents with fields `incident_id`, `status`, `severity`, `primary_threat_type`, `aggregate_score`, `attack_chain` (JSON).
- **Incident Manager (`backend/app/core/incident_manager.py`):** Groups events by source IP / user ID, correlates temporal alerts, builds attack chains via `AttackChainEngine`, calculates severity, and saves to database.
- **API Endpoint (`backend/app/api/incident.py`):** `GET /api/incidents/{incident_id}` returns incident details including `summary`, `evidence_hash`, and `attack_chain`.
- **Frontend Incident Detail (`frontend/src/app/dashboard/incidents/[incidentId]/page.tsx`):** Renders incident metadata, assigned analyst, attack chain graph, timeline, and evidence table.

---

## 2. Proposed MITRE ATT&CK Intelligence Enrichment

### 2.1 Canonical Mapper Module (`backend/app/core/mitre_mapper.py`)
A single deterministic mapper module that evaluates detection evidence (e.g. `AUTH_BRUTE_FORCE`, `HTTP_SQLI`, `PORT_SCAN`) and maps to standardized ATT&CK techniques:
- `AUTH_BRUTE_FORCE` → T1110 / Brute Force (Credential Access)
- `AUTH_PASSWORD_SPRAY` → T1110.003 / Password Spraying (Credential Access)
- `HTTP_SQLI` → T1190 / Exploit Public-Facing Application (Initial Access)
- `HTTP_XSS` → T1189 / Drive-by Compromise (Initial Access)
- `PORT_SCAN` → T1046 / Network Service Scanning (Discovery)
- Generic anomaly / Unknown → No technique (never fabricate mappings).

### 2.2 Data Model & Schema Impact
- **Database Model (`Incident`):** Add `attack_techniques = Column(JSON, nullable=True)`.
- **Alembic Migration (`004_phase5_mitre`):** Revision `004_phase5_mitre` revising `003_phase3d4`, adding `incidents.attack_techniques` JSON column.
- **Pydantic Schemas (`backend/app/schemas.py`):** Define `AttackTechnique` and `AttackTechniqueList` models.

### 2.3 API & Frontend Impact
- **API Response:** `GET /api/incidents/{incident_id}` will include `"attack_techniques": [...]`.
- **Frontend Types (`frontend/src/lib/types/api.ts`):** Add `AttackTechnique` interface to `IncidentDetail`.
- **Frontend Component (`frontend/src/components/incidents/MitreTechniquePanel.tsx`):** Render MITRE tactics, technique IDs, names, confidence, and source detection details in Incident Detail view.

### 2.4 Safety & Non-Regression Rules
- MITRE mapping is purely an **intelligence enrichment layer**.
- Existing Phase 3 detection logic, RiskEngine scoring, weights (`1.00`), correlation algorithms, and severity escalation remain **100% frozen and untouched**.
