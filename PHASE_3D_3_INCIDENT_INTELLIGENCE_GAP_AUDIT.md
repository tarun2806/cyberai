# CYBERAI — PHASE 3D.3 INCIDENT INTELLIGENCE + ADVANCED CORRELATION GAP AUDIT

**Phase**: 3D.3 — Read-Only Architecture Audit  
**Status**: ACCEPTED / READY FOR IMPLEMENTATION  
**Date**: August 13, 2026  
**Auditor**: AntiGravity AI Core Engineering Team  
**Scope**: Read-Only Audit of Incident Detection, Correlation, Scoring, Attack-Chain Reconstruction, Deduplication, Analyst UX, and Lifecycle Automation.

---

## 1. Executive Summary

Phase 3D.3 conducted an exhaustive, read-only audit of CyberAI's incident intelligence capabilities. The objective was to evaluate how threat telemetry flows from multi-agent detection through deduplication, scoring, correlation, attack-chain reconstruction, and analyst workflow presentation—identifying architectural gaps and defining the exact blueprint for next-generation incident intelligence without creating redundant ML models or unnecessary backend complexity.

### Key Audit Findings

1. **Deterministic Correlation Foundation**: [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L29-L38) successfully implements basic temporal entity correlation (same source IP / same user ID within 15 minutes). However, correlation relies solely on exact match heuristics and does not leverage graph relationships from [LateralGraph](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/lateral_graph.py#L8-L22) or attack stage context from [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L10-L24).
2. **Decoupled Intelligence Engines**: High-value signals—such as C2 beaconing analysis from [TemporalEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/temporal_engine.py#L78-L113), lateral fan-out metrics from [LateralGraph](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/lateral_graph.py#L23-L80), and MITRE ATT&CK stage sequences from [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L29-L76)—are computed during inference but are **completely ignored by IncidentManager** when computing incident severity, aggregate risk, or correlation boundaries.
3. **Naive Score Aggregation**: `Incident.aggregate_score` uses an Exponential Moving Average (`0.7 * old + 0.3 * new`), while `Incident.severity` uses a deterministic `MAX()` hierarchy. As a result, ten coordinated medium-confidence events across multiple attack vectors yield a lower severity than a single isolated high-confidence event, failing to reflect multi-vector campaign escalation.
4. **Disconnected Attack-Chain Visuals**: [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L10-L24) reconstructs MITRE ATT&CK stages (`INITIAL_ACCESS`, `EXECUTION`, `COMMAND_AND_CONTROL`, `LATERAL_MOVEMENT`, `IMPACT`), but the resulting chain is not stored in the `Incident` database model or rendered on the frontend investigation page ([page.tsx](file:///Users/pc/Documents/My%20Projects/CyberAi/frontend/app/dashboard/incidents/%5BincidentId%5D/page.tsx#L221-L251)), which renders raw JSON text for timeline events.
5. **No ML Model Required**: All 20 audit dimensions can be completely solved using existing signals, deterministic state rules, Redis sliding windows, and lightweight graph linkage within [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L29-L38). **No new ML models, database schemas, or external dependencies are needed.**

---

## 2. Inventory of Current Incident System & Dependency Map

### 2.1 System Component Inventory

| Component Name | File Path | Responsibilities & Functionality |
| :--- | :--- | :--- |
| **InferenceEngine** | [inference_engine.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/inference_engine.py#L23-L43) | Central orchestrator for feature processing, multi-agent calls, XAI generation, DB persistence, deduplication, and incident routing. |
| **SOCAgent** | [soc_agent.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/agents/soc_agent.py#L10-L25) | Fuses domain agent outputs (`NetworkAgent`, `MalwareAgent`, `PhishingAgent`, `AuthAgent`, `HTTPDetector`) into a unified risk score. |
| **CorrelationAgent** | [correlation_agent.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/agents/correlation_agent.py#L6-L14) | Evaluates cross-detector signal agreement, model conflicts, C2 beaconing correlation, and lateral movement score overrides during event analysis. |
| **RiskEngine** | [risk_engine.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/risk_engine.py#L8-L15) | Computes weighted domain ensemble risk scores and assigns baseline event severity levels (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`). |
| **TemporalEngine** | [temporal_engine.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/temporal_engine.py#L9-L31) | Redis ZSET-backed sliding window analysis for burst rates, frequency trends, and C2 periodic beacon detection. |
| **LateralGraph** | [lateral_graph.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/lateral_graph.py#L8-L22) | Redis SET/ZSET tracking of host-to-host connection fan-out and user authentication fan-out across internal assets. |
| **AttackChainEngine** | [attack_chain_engine.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L10-L24) | Heuristic reconstruction of MITRE ATT&CK stages from historical `ThreatEvent` records over a 24-hour lookback window. |
| **DeduplicationEngine** | [deduplication_engine.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/deduplication_engine.py#L26-L45) | Generates SHA-256 fingerprints of non-sensitive alert parameters; handles 5-minute Redis/DB duplicate alert suppression. |
| **IncidentManager** | [incident_manager.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L29-L38) | Manages incident creation, event attachment, severity escalation, status lifecycle transitions, assignment, notes, and timeline generation. |
| **EvidenceChain** | [evidence_chain.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/evidence_chain.py) | Provides cryptographic SHA-256 hash chaining for threat events, audit logs, and attack chain integrity. |
| **API Endpoints** | [incident.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/api/incident.py#L1-L35) | REST API exposing list filtering, detail view, status updates, analyst assignment, note appending, and canonical timeline retrieval. |
| **WebSocketManager** | [websocket_manager.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/websocket_manager.py#L9-L16) | Manages real-time WebSocket client connections and broadcasts threat alerts, status updates, and analyst assignment changes. |
| **Frontend UI** | [page.tsx](file:///Users/pc/Documents/My%20Projects/CyberAi/frontend/app/dashboard/incidents/page.tsx) & [[incidentId]/page.tsx](file:///Users/pc/Documents/My%20Projects/CyberAi/frontend/app/dashboard/incidents/%5BincidentId%5D/page.tsx) | Next.js dashboard providing incident filtering, detail view, status management, analyst notes, and event timeline visualization. |

### 2.2 Event & Incident Data Flow Dependency Map

```
Raw Telemetry Event Input
  │
  ├──> [TemporalEngine] (Redis ZSET: event rate, C2 beacon interval tracking)
  ├──> [LateralGraph]   (Redis SET/ZSET: host fan-out & user auth fan-out)
  │
  ├──> [SOCAgent] + Domain Agents (Phishing, Malware, Network, Auth, HTTP)
  │      │
  │      ├──> [RiskEngine] (Weighted ensemble score calculation)
  │      ├──> [CorrelationAgent] (Signal agreement, lateral movement score overrides)
  │      └──> [ExplainEngine] (SHAP feature attribution & decision narration)
  │
  ├──> [DeduplicationEngine] (SHA-256 Fingerprint generation & 5-min Redis/DB lookup)
  │      │
  │      ├── (If Duplicate) ──> [ThreatEvent] saved with incident_id = NULL
  │      │
  │      └── (If Unique)    ──> [IncidentManager.process_event()]
  │                                 │
  │                                 ├──> _find_matching_incident() (15-min window: source_ip / user_id)
  │                                 │      ├── Match Found ──> Attach & update EMA score & MAX severity
  │                                 │      └── No Match    ──> Create NEW Incident (INC-XXXXXXXX)
  │                                 │
  │                                 └──> [ThreatEvent] saved with linked incident_id
  │
  └──> [WebSocketManager] (Broadcasts status/assignment changes to Frontend UI)
```

---

## 3. Detailed Audit Findings Across 20 Objectives

### Step 2: Incident Correlation Audit

* **Correlation Logic**: [IncidentManager._find_matching_incident](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L142-L211) evaluates active incidents (`OPEN` or `INVESTIGATING`) within a configurable correlation window (`correlation_window_seconds = 900`, 15 minutes) and event count cap (`max_events_per_incident = 1000`).
* **Correlation Rules**:
  * **Rule A**: Same `source_ip` AND same `user_id` (Strongest match).
  * **Rule B**: Same `user_id` (User match across roaming IPs).
  * **Rule C**: Same `source_ip` ONLY (Used only when `user_id` is null, preventing corporate NAT collision).
  * **Rule D**: Soft threat-type matching (prefers matching primary threat type, but allows multi-vector grouping).
* **Missing Correlation Keys**: Does NOT correlate on `destination_ip`, host/asset ID, malware family, MITRE technique, HTTP endpoint/URI, temporal velocity bursts, or graph node adjacency.
* **Unused Intelligence Signals**:
  1. `beaconing_analysis` from `TemporalEngine`: Calculated in inference, but never passed to `IncidentManager`.
  2. `lateral_results` from `LateralGraph`: Detects internal fan-out, but `IncidentManager` remains blind to lateral hops.
  3. `attack_chain` from `AttackChainEngine`: Reconstructed for the source IP, but completely ignored during incident correlation.
  4. `confidence_basis` / `ai_confidence`: Not evaluated by `IncidentManager`.

### Step 3: Incident Scoring Intelligence Audit

* **Aggregate Score Calculation**: `Incident.aggregate_score` uses an Exponential Moving Average ([incident_manager.py:L275-L278](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L275-L278)):
  $$\text{Score}_{\text{new}} = (\text{Score}_{\text{old}} \times 0.7) + (\text{Score}_{\text{event}} \times 0.3)$$
* **Severity Escalation**: `Incident.severity` uses a deterministic `MAX()` comparison ([incident_manager.py:L310-L327](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L310-L327)): `severity = max(current_severity, event_severity)`.
* **Critical Scoring Flaws**:
  * **No Frequency / Volume Weighting**: 100 repeated `MEDIUM` threats yield a `MEDIUM` severity and a score hovering around ~0.45.
  * **No Diversity Amplification**: An incident containing Network + Auth + HTTP + Malware events receives no score boost for vector diversity compared to an incident with 4 network scans.
  * **Single Event vs. Coordinated Campaign**: A single isolated `CRITICAL` event immediately creates a `CRITICAL` incident (score 0.90), while 10 coordinated `MEDIUM` events spanning reconnaissance, auth failures, and SQLi remain capped at `MEDIUM` (score ~0.45).

### Step 4: Attack-Chain Correlation Audit

* **Current Implementation**: [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L17-L24) defines 6 stages: `INITIAL_ACCESS`, `EXECUTION`, `PERSISTENCE`, `COMMAND_AND_CONTROL`, `LATERAL_MOVEMENT`, `IMPACT`.
* **Gaps in Stage Mapping**:
  * [_map_event_to_stage()](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L78-L110) only generates 5 stages: `INITIAL_ACCESS`, `EXECUTION`, `COMMAND_AND_CONTROL`, `LATERAL_MOVEMENT`, `IMPACT`. `PERSISTENCE` is defined in the dictionary but never produced in code.
  * Missing core MITRE ATT&CK tactics: `RECONNAISSANCE`, `RESOURCE_DEVELOPMENT`, `PRIVILEGE_ESCALATION`, `CREDENTIAL_ACCESS`, `DISCOVERY`, `EXFILTRATION`.
* **Systemic Disconnection**: `AttackChainEngine` operates as a standalone diagnostic query during event analysis. It does **not** persist chain metadata into `incidents` table, does **not** influence `Incident.severity`, and is **not rendered on the Incident Detail Page**.

### Step 5: Cross-Vector Correlation Audit

* **Behavior Analysis**: If Phishing, Auth Failure, Network Anomaly, Port Scan, Malware, and SQLi occur with the **same `user_id` or same `source_ip`** within 15 minutes:
  * `IncidentManager` successfully groups them into **ONE incident** and updates `primary_threat_type = "MULTI_VECTOR"`.
* **Failure Scenario**: If an attacker initiates Phishing on workstation IP-1 (`user@corp.com`), pivots to compromise Server IP-2 (without `user_id` attached), and executes C2 beaconing from IP-2:
  * `IncidentManager` creates **TWO separate incidents** (one for IP-1, one for IP-2) because entity linkage across IP transitions (lateral graph correlation) is not evaluated during correlation lookup.

### Step 6: Temporal Intelligence Audit

* **Temporal Engine State**: [TemporalEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/temporal_engine.py#L9-L31) manages Redis ZSET keys for sliding window rate tracking (`window_seconds = 60`), feature history list (capped at 20 entries), and connection interval tracking for C2 beacon detection.
* **Scope Restriction**: Temporal analysis is used exclusively for single-event detection enrichment inside `InferenceEngine` and `SOCAgent`. `IncidentManager` does **not** check Redis temporal keys, event velocity trends, or burst states when deciding whether to correlate or escalate an incident.

### Step 7: Incident Deduplication Audit

* **Deduplication Logic**: [DeduplicationEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/deduplication_engine.py#L103-L137) hashes `source_ip`, `destination_ip`, `threat_type`, `severity`, and `user_id` into a SHA-256 fingerprint with a 300-second (5-minute) TTL in Redis and DB.
* **Exact vs. Near-Duplicate Behavior**:
  * **Cross-Vector (Distinct Threat Types)**: SQLi (`threat_type = HTTP`) and Network Scan (`threat_type = NETWORK`) generate different fingerprints and are correctly treated as distinct events.
  * **Same-Vector Near-Duplicates**: Two HTTP attacks (e.g., an SQLi probe followed by an XSS attempt) sharing `source_ip`, `destination_ip`, `severity`, and `user_id` will derive `threat_type = HTTP` for both, generating the **exact same fingerprint**. The second event is suppressed as a duplicate (`is_duplicate = True`) and dropped from incident correlation, causing potential loss of secondary attack vector telemetry.

### Step 8: Related Incident Detection Audit

* **Current Support**: **0% Existing Foundation**.
* `Incident` model has no `parent_id`, `root_incident_id`, or `related_incidents` fields.
* `IncidentManager` has no query methods to identify related incidents across expired correlation windows, shared destination IPs, or common malware signatures.

### Step 9: Incident Prioritization Audit

* **Current Behavior**: The REST API (`GET /api/incident`) sorts incidents strictly by `created_at DESC` ([incident.py:L96](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/api/incident.py#L96)).
* **Impact**: Prioritization is purely chronological. A newly created `LOW` severity alert appears above an ongoing `CRITICAL` multi-vector campaign created 10 minutes earlier.

### Step 10: Analyst Investigation Assistance Audit

* **Detail Page Audit**: [frontend/app/dashboard/incidents/[incidentId]/page.tsx](file:///Users/pc/Documents/My%20Projects/CyberAi/frontend/app/dashboard/incidents/%5BincidentId%5D/page.tsx)
  * **Present**: Status selector, Severity badge, Aggregate score, Source IP, User ID, First/Last seen, Analyst Notes list/form, and a Timeline section.
  * **Deficiencies**: The timeline renders raw JSON output (`JSON.stringify(entry.data, null, 2)`).
  * **Missing**: Visual Attack-Chain stage progression, SHAP/XAI feature explanations, MITRE ATT&CK technique tags, recommended analyst response actions, affected asset inventory, and related incident links.

### Step 11: Automated Incident Summary Audit

* **Summary Generator**: [generate_comprehensive_summary()](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L384-L458) builds a string by interpolating verified database fields (`severity`, `primary_threat_type`, `user_id`/`source_ip`, `event_count`, duration, and notes count).
* **Veracity**: **100% Deterministic and Grounded**. Zero risk of AI hallucination. Uses actual event data from PostgreSQL.

### Step 12: False Positive Reduction & Multi-Signal Escalation Audit

* **Current Gap**: `IncidentManager` cannot escalate incident priority based on multi-signal convergence. Three weak signals (Port Scan + Auth Anomaly + HTTP Anomaly) produce `severity = MAX(LOW, MEDIUM, MEDIUM) = MEDIUM`. Multi-vector escalation rules are absent in `IncidentManager`.

### Step 13: Incident Lifecycle Automation Audit

* **Lifecycle State Machine**: `OPEN` → `INVESTIGATING` → `CONTAINED` → `RESOLVED` → `CLOSED`.
* **Automation Level**: **100% Manual**. All status updates require explicit REST API calls from analysts ([incident.py:L246-L294](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/api/incident.py#L246-L294)). No automated transitions exist (e.g., auto-transitioning to `INVESTIGATING` upon assignment or auto-containing upon automated IP block).

### Step 14: Frontend Investigation UX Audit

* **List View**: Clean, responsive table with filter dropdowns (Status, Severity, Assignment) and real-time WebSocket refresh.
* **Detail View**: High cognitive friction due to raw JSON dumps in the timeline. Lacks interactive visual components for attack progression or forensic evidence.

### Step 15: Duplication Audit

* **Canonical Components Verified**:
  * **Correlation**: [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L29-L38) is canonical for incident creation/grouping.
  * **Deduplication**: [DeduplicationEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/deduplication_engine.py#L26-L45) is canonical for event hash suppression.
  * **Risk Scoring**: [RiskEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/risk_engine.py#L8-L15) is canonical for event threat calculation.
  * **Attack Chains**: [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py#L10-L24) is canonical for kill-chain mapping.
  * **Summaries**: [IncidentManager.generate_comprehensive_summary](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py#L384-L458) is canonical.
* **No Redundant Engines**: No duplicate code structures were found across backend services.

### Step 16: Test Coverage Audit

* **Existing Test Suite**:
  * `test_incident_manager.py`: 16 tests covering event creation, same IP/user grouping, multi-vector assignment, severity escalation, and corporate NAT bounding.
  * `test_deduplication_engine.py`: Tests fingerprint creation, Redis/DB lookups, and duplicate suppression.
* **Coverage Gaps**:
  1. Attack-chain persistence to incidents.
  2. Multi-vector severity score escalation algorithms.
  3. WebSocket broadcast triggers for incident creation and update events.
  4. Related incident lookup endpoints.
  5. UI timeline formatting schema validation.

### Step 17: Performance & Scalability Audit

* **Database Optimization**: `_find_matching_incident` queries are fast, backed by composite indexes: `ix_incident_source_last_seen`, `ix_incident_user_last_seen`, `ix_incident_status_last_seen`.
* **Redis Bounding**: Keys utilize explicit TTLs (300s for deduplication, window + 3600s for temporal zsets). Unbounded growth is prevented.
* **WebSocket Storm Prevention**: Broadcasts must avoid sending raw high-frequency telemetry; events should be scoped to incident-level creation, status transition, and assignment updates.

### Step 18: Security & Forensic Audit

* **RBAC Controls**: Incident read endpoints require `require_viewer`; status update, assignment, and note creation endpoints strictly enforce `require_analyst`.
* **Evidence Integrity**: `evidence_hash` (SHA-256) ensures tamper-evident record keeping for incident states without storing plain-text credentials or sensitive PII.

---

## 4. Comprehensive Gap Matrix

| Capability | Exists | Partial | Missing | Existing Component | Recommended Approach | Priority |
| :--- | :---: | :---: | :---: | :--- | :--- | :---: |
| **Incident Entity Correlation** | | **X** | | [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py) | Expand correlation keys to include `dest_ip` and `LateralGraph` hop relationships. | **HIGH** |
| **Multi-Vector Escalation** | | | **X** | [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py) | Escalate severity and aggregate score when distinct domain vectors converge in an incident. | **HIGH** |
| **Frequency/Velocity Scoring** | | | **X** | [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py) | Incorporate event count and rate multiplier into `aggregate_score` calculation. | **MEDIUM** |
| **Attack-Chain Integration** | | **X** | | [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py) | Store `attack_chain` JSON in `Incident` model and render visual timeline on Frontend. | **HIGH** |
| **MITRE ATT&CK Mapping** | | **X** | | [AttackChainEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/attack_chain_engine.py) | Complete missing MITRE stage rules (`CREDENTIAL_ACCESS`, `EXFILTRATION`, `RECONNAISSANCE`). | **MEDIUM** |
| **Deduplication Fingerprinting**| | **X** | | [DeduplicationEngine](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/deduplication_engine.py) | Include specific detection sub-category/endpoint in fingerprint to prevent false suppression. | **MEDIUM** |
| **Related Incident Detection** | | | **X** | None | Add `get_related_incidents()` querying shared entities (`source_ip`, `user_id`, `dest_ip`). | **HIGH** |
| **Incident Prioritization** | | | **X** | `api/incident.py` | Implement composite priority score formula combining Severity, Aggregate Score, and Recency. | **HIGH** |
| **Analyst UI Investigation UX**| | **X** | | Frontend `incidents/[id]/page.tsx` | Replace raw JSON timeline with structured Attack-Chain stage cards & XAI summary widgets. | **HIGH** |
| **WebSocket Real-time Stream** | | **X** | | [websocket_manager.py](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/websocket_manager.py) | Trigger `broadcast_incident_created` and `broadcast_incident_updated` from `InferenceEngine`. | **MEDIUM** |
| **Automated Lifecycle Rules** | | | **X** | [IncidentManager](file:///Users/pc/Documents/My%20Projects/CyberAi/backend/app/core/incident_manager.py) | Auto-transition incident to `INVESTIGATING` when assigned to an analyst. | **LOW** |
| **Evidence Summary Verification**| **X** | | | `generate_comprehensive_summary` | Retain deterministic template generation; add XAI top feature callouts. | **LOW** |

---

## 5. Architectural Recommendations

To address all identified gaps with maximum reliability and minimum complexity, we recommend a **Deterministic Signal Enhancement** strategy. **No new ML models, databases, or third-party engines are required.**

```
                           ┌──────────────────────────────────────────┐
                           │            InferenceEngine               │
                           └────────────────────┬─────────────────────┘
                                                │
                                    (Analyzes Threat Event)
                                                │
                           ┌────────────────────▼─────────────────────┐
                           │          DeduplicationEngine             │
                           │   (Fine-grained sub-category hashing)    │
                           └────────────────────┬─────────────────────┘
                                                │
                                          (Unique Event)
                                                │
                           ┌────────────────────▼─────────────────────┐
                           │           IncidentManager                │
                           │                                          │
                           │  1. Expanded Entity Match (IP/User/Dest) │
                           │  2. Graph Hop Linkage (LateralGraph)     │
                           │  3. Multi-Vector Score Escalation        │
                           │  4. Attack-Chain Metadata Attachment     │
                           └────────────────────┬─────────────────────┘
                                                │
                                         (Updates State)
                                                │
           ┌────────────────────────────────────┼────────────────────────────────────┐
           │                                    │                                    │
┌──────────▼───────────┐            ┌───────────▼───────────┐            ┌───────────▼───────────┐
│   Database (Psql)    │            │  WebSocketManager     │            │ Next.js Frontend UX   │
│  - Attack Chain JSON │            │  - Incident Created   │            │  - Visual Kill Chain  │
│  - Priority Score    │            │  - Incident Updated   │            │  - XAI Feature Cards  │
└──────────────────────┘            └───────────────────────┘            └───────────────────────┘
```

### Strategic Component Enhancements

1. **Enhanced Correlation in `IncidentManager`**:
   * Incorporate `dest_ip` and `LateralGraph` node relationships into matching queries so cross-IP pivot attacks are unified into a single incident.
2. **Multi-Vector & Volume Score Escalation**:
   * Replace simple EMA scoring with a composite formula:
     $$\text{PriorityScore} = \text{BaseScore} \times (1 + 0.2 \times (\text{UniqueVectors} - 1)) \times (1 + 0.1 \times \log_{10}(\text{EventCount}))$$
   * Automatically escalate `severity` to `CRITICAL` if $\ge 3$ distinct threat categories (e.g., Auth + HTTP + Malware) are recorded within an incident.
3. **Integrated Attack Chains**:
   * Call `AttackChainEngine.reconstruct()` during `_update_incident()` and store the JSON in an `attack_chain` column on `Incident`.
4. **Interactive Analyst UI Widgets**:
   * Replace the raw JSON timeline in `[incidentId]/page.tsx` with a step-by-step visual Attack Chain card sequence, MITRE stage badges, and actionable next steps.

---

## 6. Prioritized Implementation Roadmap

### Phase 3D.4 — Backend Intelligence Core
* Expand `IncidentManager._find_matching_incident()` with multi-entity & lateral graph lookup.
* Implement Multi-Vector and Volume score escalation logic in `IncidentManager._update_incident()`.
* Store `attack_chain` metadata directly in `Incident` model.
* Implement `get_related_incidents()` query endpoint.

### Phase 3D.5 — Frontend Analyst UX & Real-Time Stream
* Wire `InferenceEngine` to trigger `broadcast_incident_created` and `broadcast_incident_updated`.
* Redesign `[incidentId]/page.tsx` with visual Attack-Chain stage timelines and XAI evidence badges.
* Add Related Incidents drawer to the Incident Detail page.

---

## 7. Explicitly Deferred Capabilities

The following capabilities are explicitly deferred as unnecessary for the current phase:

1. **New ML Models**: Existing ML classifiers + deterministic rule engines provide sufficient accuracy.
2. **Graph Database Migration (e.g., Neo4j)**: PostgreSQL + Redis ZSETs meet all graph fan-out requirements efficiently.
3. **LLM-Based Automated Remediation**: Automated mitigation must follow deterministic PolicyEngine rules to avoid hallucinated network changes.

---

## 8. Final Verdict

```
===============================================================================
PHASE 3D.3 STATUS: READY FOR IMPLEMENTATION
===============================================================================
```

The audit is complete. The system architecture, data flows, scoring formulas, attack-chain integration paths, and UX enhancements are fully mapped. Phase 3D.4 implementation can proceed immediately upon approval.
