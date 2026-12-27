# Phase 3D: Detection Correlation + SOC Intelligence Gap Audit

**Audit Date:** 2026-08-12  
**Audit Scope:** Detection correlation, threat correlation, event correlation, temporal correlation, multi-signal reasoning, alert aggregation, incident grouping, attack-chain detection, evidence aggregation, confidence aggregation, risk aggregation, SOC decision making, analyst explanations, threat history, duplicate alert handling  
**Audit Method:** Read-only codebase and architecture inspection

---

## Executive Summary

**PHASE 3D STATUS: PARTIALLY READY — CORRELATION FOUNDATION REQUIRED**

CyberAI has **strong foundational correlation capabilities** but lacks **true real-time incident grouping**. The system performs excellent score fusion, cross-vector correlation, and forensic attack chain reconstruction, but cannot group multiple detections into a single incident in real-time.

**Key Findings:**
- **Score Fusion:** Excellent - SOCAgent fuses signals from 7 detection domains
- **Cross-Vector Correlation:** Good - CorrelationAgent detects multi-vector attacks, C2 beaconing, lateral movement
- **Attack Chain Reconstruction:** Excellent - AttackChainEngine provides forensic MITRE ATT&CK stage mapping
- **Temporal Correlation:** Good - TemporalEngine provides IP-based sliding window analysis and C2 beacon detection
- **Lateral Movement Detection:** Good - LateralGraph provides host/user fan-out analysis
- **Evidence Aggregation:** Good - individual_scores preserved, explanation aggregated
- **Incident Grouping:** **MISSING** - No incident_id or correlation_id to group related events
- **Duplicate Alert Deduplication:** **MISSING** - No deduplication logic
- **Real-Time Incident Creation:** **MISSING** - AttackChainEngine is forensic (post-hoc), not real-time

**Conclusion:** CyberAI has the correlation foundation but needs an incident grouping layer to transform multiple detections into unified incidents for SOC analysts.

---

## 1. Current Detection Architecture

### Detection Capabilities Mapping

| Detection | Component | Input | Output | Score | Evidence |
|-----------|-----------|-------|--------|-------|----------|
| **Malware** | MalwareAgent | malware_features (dict) | threat_score (0-1) | ✅ | ✅ Static PE headers, runtime behavior |
| **Phishing URL** | PhishingAgent | url (string) | url_threat (0-1) | ✅ | ✅ Lexical features (8 features) |
| **Phishing Email** | PhishingAgent | email_text (string) | email_threat (0-1) | ✅ | ✅ TF-IDF features |
| **Network Anomaly** | NetworkAgent | network features (dict) | threat_score (0-1) | ✅ | ✅ Isolation Forest decision function |
| **Zero-Day** | NetworkAgent | network features (dict) | zeroday_score (0-1) | ✅ | ✅ Isolation Forest anomaly score |
| **Port Scan** | PortScanDetector | network features (dict) | threat_score (0-1) | ✅ | ✅ Vertical/horizontal port scan patterns |
| **Brute Force** | AuthAgent | auth events | threat_score (0-1) | ✅ | ✅ Failed login count, time window |
| **Password Spray** | AuthAgent | auth events | threat_score (0-1) | ✅ | ✅ Multiple accounts, single password |
| **SQL Injection** | HTTPDetector | HTTP request | threat_score (0-1) | ✅ | ✅ SQL pattern matching |
| **XSS** | HTTPDetector | HTTP request | threat_score (0-1) | ✅ | ✅ XSS pattern matching |

**Status:** All 10 detection capabilities are implemented and functional.

---

## 2. Existing Correlation Logic

### Correlation Logic Classification

| Component | Type | Classification | Purpose |
|-----------|------|----------------|---------|
| CorrelationAgent | Cross-vector correlation | REAL CORRELATION | Detects multi-vector attacks, C2 beaconing, lateral movement |
| SOCAgent | Score fusion | SCORE FUSION | Combines domain scores into unified risk |
| RiskEngine | Risk calculation | SCORE FUSION | Weighted sum of domain scores |
| TemporalEngine | Temporal state | TEMPORAL STATE | IP-based sliding window, C2 beacon detection |
| LateralGraph | Entity correlation | REAL CORRELATION | Host/user fan-out analysis |
| AttackChainEngine | Forensic reconstruction | EVIDENCE ONLY | Post-hoc MITRE ATT&CK stage mapping |
| EvidenceChain | Cryptographic integrity | EVIDENCE ONLY | Event chain sealing and verification |

**Status:** Multiple correlation mechanisms exist but are fragmented across components.

---

## 3. CorrelationAgent Analysis

### Component: `backend/app/agents/correlation_agent.py`

**Inputs:**
- `scores`: Dictionary of domain scores (network_score, malware_score, phishing_url_score, etc.)
- `extra_context`: Dictionary containing fusion, temporal, source_ip, dest_ip, user_id, attack_chain data

**Correlation Capabilities:**

1. **Model Disagreement Detection** (lines 24-29)
   - Detects when primary and secondary models disagree (>0.4 disagreement)
   - Escalates for manual review

2. **C2 Beaconing Correlation** (lines 31-42)
   - Correlates periodic traffic with malware behavior
   - Detects stealth beacons (low volume, high periodicity)

3. **Lateral Movement Analysis** (lines 43-65)
   - Uses LateralGraph to track host-to-host interactions
   - Detects host fan-out (≥5 distinct dest IPs)
   - Detects user fan-out (≥3 distinct hosts)
   - FORCE_CRITICAL escalation for high-risk lateral movement

4. **Multi-Vector Attack Detection** (lines 66-68)
   - Detects Network + Malware/Phishing alignment

5. **Attack Chain Narrative Enrichment** (lines 70-75)
   - Incorporates forensic chain data from AttackChainEngine

6. **Zero-Day Agreement Detection** (lines 81-86)
   - Correlates Zero-Day anomaly with baseline network model

7. **Conflict Detection** (lines 88-90)
   - Detects passive malware (high malware, zero network)

**Output:**
- `correlation_notes`: List of correlation observations

**Status:** **SCORE FUSION + CROSS-VECTOR CORRELATION** - Does not create incidents, only adds correlation notes.

---

## 4. SOCAgent Analysis

### Component: `backend/app/agents/soc_agent.py`

**Inputs:**
- `event_telemetry`: Dictionary containing network, phishing, malware, auth, http data

**Process Flow:**

1. **Parallel Observation & Decision** (lines 31-64)
   - Calls each domain agent independently
   - PhishingAgent, MalwareAgent, NetworkAgent, AuthAgent, HTTPDetector

2. **Score Aggregation** (lines 66-75)
   - Extracts scores from all domain results
   - Creates `scores_for_fusion` dictionary

3. **Strategic Correlation** (line 78)
   - Calls CorrelationAgent with scores and extra context
   - Returns `correlation_alignment` (list of notes)

4. **Final Risk Fusion** (lines 80-88)
   - Boosts network score if beaconing detected
   - Calls RiskEngine.calculate_risk()
   - Returns `aggregate_score` (0-1)

5. **Global Action Authorization** (lines 90-101)
   - Calls PolicyEngine for action approval
   - Returns action plan

**Output:**
- `unified_risk_score`: Final aggregate score (0-100)
- `domain_results`: Individual domain results
- `correlations`: Correlation notes from CorrelationAgent
- `action_plan`: Authorized actions
- `status`: SECURE or FAIL_SUSPICIOUS

**Status:** **SCORE FUSION** - Combines scores but does not group events into incidents.

---

## 5. RiskEngine Analysis

### Component: `backend/app/core/risk_engine.py`

**Inputs:**
- `scores`: Dictionary of domain scores (0-1)
- `criticality`: Asset importance multiplier (1.0-2.0)

**Calculation Method:**

1. **Weighted Sum** (lines 57-61)
   - Uses ensemble weights from models.yaml:
     - network: 0.19
     - phishing: 0.25 (url 0.14 + email 0.11)
     - malware: 0.19
     - zeroday: 0.09
     - auth: 0.13
     - http: 0.15

2. **Criticality Amplification** (line 64)
   - Multiplies weighted score by criticality
   - Caps at 1.0

3. **Severity Determination** (lines 66-77)
   - CRITICAL: ≥0.85
   - HIGH: ≥0.65
   - MEDIUM: ≥0.40
   - LOW: ≥0.15
   - INFORMATIONAL: <0.15

**Output:**
- `aggregate_score`: Final weighted score (0-1)
- `severity`: Severity level
- `is_actionable`: Boolean (score > 0.50)

**Status:** **SCORE FUSION** - Pure mathematical combination, no event correlation.

---

## 6. InferenceEngine Flow

### Component: `backend/app/inference_engine.py`

**Current-State Flow Diagram:**

```
HTTP/Event Request
      ↓
InferenceEngine.analyze_event()
      ↓
1. Pre-process Temporal & Beaconing Context
      ↓
2. Attack Chain Reconstruction (Forensics)
      ↓
3. SOCAgent.analyze_full_spectrum()
      ↓
   ├─ PhishingAgent.observe() → decide()
   ├─ MalwareAgent.observe() → decide()
   ├─ NetworkAgent.observe() → decide()
   ├─ AuthAgent.observe() → decide()
   └─ HTTPDetector.analyze()
      ↓
4. Score Aggregation (SOCAgent)
      ↓
5. CorrelationAgent.correlate()
      ↓
6. RiskEngine.calculate_risk()
      ↓
7. TemporalEngine.analyze_behavior()
      ↓
8. ConfidenceAgent.calculate_confidence()
      ↓
9. OrchestrationAgent.orchestrate()
      ↓
10. ExplainEngine.explain()
      ↓
11. StateEngine.update_state()
      ↓
12. Auditor.log_event()
      ↓
13. save_threat_event() (DB persistence)
      ↓
Final Response
```

**Key Observation:** The flow processes ONE event at a time. There is no mechanism to group multiple events into an incident.

**Status:** **PER-EVENT PROCESSING** - No incident grouping in the flow.

---

## 7. TemporalEngine Analysis

### Component: `backend/app/core/temporal_engine.py`

**State Storage:**
- **IP-based keys:** `cyberai:temporal:ip:{source_ip}`
- **Feature history:** `cyberai:temporal:features:{source_ip}`
- **Connection tracking:** `cyberai:temporal:conn:{source_ip}:{dest_ip}`

**State Retention:**
- **Time window:** 60 seconds (configurable)
- **TTL:** window_seconds + 3600 (1 hour buffer)
- **Feature history:** Max 20 features (fixed size list)

**Capabilities:**

1. **Event Recording** (lines 33-76)
   - Stores timestamp:score pairs in ZSET
   - Stores feature history in list
   - Tracks connection intervals for beaconing
   - Auto-prunes old entries

2. **C2 Beaconing Detection** (lines 78-113)
   - Analyzes connection intervals
   - Calculates coefficient of variation (CV)
   - Flags as beacon if CV < 0.15
   - Requires ≥5 connections

3. **Behavior Analysis** (lines 115-188)
   - Calculates event rate in time window
   - Calculates average threat score
   - Detects trend (INCREASING/DECREASING/STABLE)
   - Risk assessment based on rate and trend

**Entity Tracking:**
- **Source IP:** ✅ Primary key for all temporal state
- **Destination IP:** ✅ Tracked for beaconing
- **User ID:** ❌ Not tracked in temporal state
- **Account:** ❌ Not tracked
- **Session:** ❌ Not tracked

**Status:** **IP-BASED TEMPORAL STATE** - Good for network correlation, no user/account correlation.

---

## 8. Database Event Storage

### Component: `backend/app/db/models.py`

**ThreatEvent Model Fields:**

| Field | Type | Indexed | Used for Correlation? |
|-------|------|---------|----------------------|
| id | Integer | ✅ | ❌ Primary key only |
| timestamp | DateTime | ✅ | ✅ Temporal queries |
| threat_score | Integer | ✅ | ❌ Severity only |
| severity | String | ✅ | ❌ Severity only |
| action | String | ❌ | ❌ Response only |
| explanation | Text | ❌ | ❌ Explanation only |
| source_ip | String | ✅ | ✅ IP-based correlation |
| destination_ip | String | ❌ | ✅ Beaconing correlation |
| threat_type | String | ❌ | ❌ Type only |
| confidence | Float | ❌ | ❌ Confidence only |
| temporal_risk | String | ❌ | ❌ Risk only |
| initiated_by_user | String | ✅ | ✅ User correlation |
| request_id | String | ✅ | ✅ Request tracing |
| individual_scores | JSON | ❌ | ✅ Score preservation |
| temporal_data | JSON | ❌ | ✅ Temporal context |
| agent_decision | JSON | ❌ | ✅ Decision preservation |
| raw_features | JSON | ❌ | ✅ Feature preservation |
| **incident_id** | **N/A** | **❌** | **❌ MISSING** |
| **correlation_id** | **N/A** | **❌** | **❌ MISSING** |

**AttackChain Model Fields:**

| Field | Type | Indexed | Used for Correlation? |
|-------|------|---------|----------------------|
| id | Integer | ✅ | ❌ Primary key only |
| source_ip | String | ✅ | ✅ IP-based correlation |
| user_id | String | ✅ | ✅ User correlation |
| narrative | Text | ❌ | ❌ Explanation only |
| chain_data | JSON | ❌ | ✅ Stage preservation |
| confidence | Float | ❌ | ❌ Confidence only |
| timestamp | DateTime | ✅ | ✅ Temporal queries |
| status | String | ❌ | ❌ Status only |
| chain_hash | String | ✅ | ❌ Integrity only |

**Status:** **NO INCIDENT GROUPING FIELDS** - ThreatEvent has no incident_id or correlation_id.

---

## 9. Event IDs and Correlation IDs

### Search Results

**Existing IDs:**
- `event_id`: ❌ Not found (only `id` as primary key)
- `request_id`: ✅ Found in ThreatEvent (for request tracing)
- `session_id`: ✅ Found in UserSession (for authentication)
- `correlation_id`: ❌ Not found
- `incident_id`: ❌ Not found

**Gap Analysis:**
- **No stable identifier** exists to group multiple detections into one incident
- `request_id` is per-request, not per-incident
- `session_id` is for authentication, not threat correlation
- No mechanism to link related ThreatEvent records

**Status:** **NO INCIDENT IDENTIFIER** - Critical gap for incident группировка.

---

## 10. Current Event Boundaries

**Current Definition:**
- **One HTTP Request = One Event**
- **One Network Observation = One Event**
- **One Authentication Event = One Event**
- **One Malware Upload = One Event**

**Evidence:**
- InferenceEngine processes one `request_data` per call
- SOCAgent calls all agents on the same event_telemetry
- One ThreatEvent record saved per InferenceEngine.analyze_event() call
- No batching or grouping of multiple events

**Status:** **PER-REQUEST BOUNDARY** - No concept of multi-event incidents.

---

## 11. Multi-Signal Scenario Analysis

### Scenario A — Reconnaissance (Same Source IP)

**Events:**
1. Port Scan detected
2. Network anomaly detected

**Current Behavior:**
- Event 1: Creates ThreatEvent with port_scan_score
- Event 2: Creates ThreatEvent with network_score
- **No grouping** - Two separate ThreatEvent records
- TemporalEngine tracks both under same source_ip
- CorrelationAgent may note "Multi-vector alignment"
- **Result:** TWO UNRELATED ALERTS

**Status:** **NOT GROUPED** - Events remain separate.

---

### Scenario B — Credential Attack (Same Source IP)

**Events:**
1. 10 failed logins
2. Password Spray detected

**Current Behavior:**
- Event 1: Creates ThreatEvent with auth_score (brute force)
- Event 2: Creates ThreatEvent with auth_score (password spray)
- **No grouping** - Two separate ThreatEvent records
- TemporalEngine tracks event rate (may detect high rate)
- **Result:** TWO UNRELATED ALERTS

**Status:** **NOT GROUPED** - Events remain separate.

---

### Scenario C — Web Attack (Same Source)

**Events:**
1. SQL Injection detected
2. XSS detected
3. Network anomaly detected

**Current Behavior:**
- Event 1: Creates ThreatEvent with http_score (SQLi)
- Event 2: Creates ThreatEvent with http_score (XSS)
- Event 3: Creates ThreatEvent with network_score
- **No grouping** - Three separate ThreatEvent records
- CorrelationAgent may note "Multi-vector alignment"
- **Result:** THREE UNRELATED ALERTS

**Status:** **NOT GROUPED** - Events remain separate.

---

### Scenario D — Multi-Stage Attack

**Events:**
1. Port Scan
2. Password Spray
3. SQL Injection
4. Malware detection
5. Network anomaly

**Current Behavior:**
- Events 1-5: Creates five separate ThreatEvent records
- AttackChainEngine.reconstruct() can query historical events and build chain
- **BUT** this is forensic (post-hoc), not real-time
- **Result:** FIVE UNRELATED ALERTS (forensic chain available on-demand)

**Status:** **FORENSIC ONLY** - Real-time grouping not available.

---

## 12. Duplicate Alert Analysis

### Search Results

**Keywords Searched:**
- `deduplicate`: ❌ Not found
- `cooldown`: ❌ Not found
- `aggregation`: ❌ Not found (except score aggregation)
- `suppression`: ❌ Not found
- `alert grouping`: ❌ Not found
- `rate limiting`: ❌ Not found

**Current Behavior:**
- **No deduplication logic** exists
- Same source + same destination + same attack + same time window = multiple alerts
- TemporalEngine tracks event rate but does not suppress duplicates
- **Result:** DUPLICATE ALERTS SUPPORTED (unintentionally)

**Status:** **NOT SUPPORTED** - No duplicate alert handling.

---

## 13. Temporal Correlation

### Existing Time Windows

| Component | Time Window | Purpose |
|-----------|-------------|---------|
| TemporalEngine | 60 seconds (configurable) | IP-based event rate analysis |
| TemporalEngine | 60 seconds (configurable) | C2 beaconing interval analysis |
| LateralGraph | 3600 seconds (1 hour) | Host/user fan-out analysis |
| AttackChainEngine | 24 hours (configurable) | Forensic chain reconstruction |

### Correlation Capability

**Event A at T0 + Event B at T0+30s + Event C at T0+2min + Event D at T0+5min:**

- **TemporalEngine:** Can correlate all events under same source_ip
- **AttackChainEngine:** Can reconstruct as forensic chain
- **Real-time grouping:** ❌ NOT AVAILABLE

**Status:** **TEMPORAL CORRELATION EXISTS** but not for real-time incident grouping.

---

## 14. Entity Correlation

### Entity Availability

| Entity | Available | Used for Correlation | Component |
|--------|-----------|-----------|------------|
| Source IP | ✅ | ✅ | TemporalEngine, AttackChainEngine |
| Destination IP | ✅ | ✅ | TemporalEngine (beaconing), LateralGraph |
| User | ✅ | ✅ | AttackChainEngine, LateralGraph |
| Account | ❌ | ❌ | N/A |
| Session | ✅ | ❌ | UserSession (auth only) |
| Host | ❌ | ❌ | N/A |
| URL | ✅ | ❌ | PhishingAgent (detection only) |
| File hash | ❌ | ❌ | N/A |

**Status:** **PARTIAL ENTITY CORRELATION** - IP and user correlation available, others missing.

---

## 15. Attack Chain Capability

### Component: `backend/app/core/attack_chain_engine.py`

**MITRE ATT&CK Stages Defined:**

```python
STAGES = {
    "INITIAL_ACCESS": ["PHISHING", "EXPLOIT_EXTERNAL"],
    "EXECUTION": ["MALWARE_RUN", "SCRIPT_EXEC"],
    "PERSISTENCE": ["MALWARE_PERSIST", "REGISTRY_MOD"],
    "COMMAND_AND_CONTROL": ["C2_BEACON", "REVERSE_SHELL"],
    "LATERAL_MOVEMENT": ["LATERAL_MOVE", "CREDENTIAL_DRIVE"],
    "IMPACT": ["DDOS", "DATA_EXFIL", "ENCRYPTION"]
}
```

**Capabilities:**

1. **Historical Event Query** (lines 34-43)
   - Queries ThreatEvent by source_ip or user_id
   - Lookback window: 24 hours (configurable)

2. **Stage Mapping** (lines 78-110)
   - Maps events to MITRE ATT&CK stages
   - Heuristic mapping based on scores and types

3. **Narrative Generation** (lines 112-123)
   - Constructs human-readable timeline

4. **Confidence Calculation** (lines 125-140)
   - Estimates chain confidence based on sequence completeness

**Status:** **FORENSIC ONLY** - Excellent post-hoc reconstruction, not real-time incident creation.

---

## 16. Evidence Aggregation

### Current Behavior

**Example Scenario:**
```
Incident: SUSPICIOUS ACTIVITY

Evidence:
- Port scan detected ✅ (individual_scores.network_score)
- 17 authentication failures ✅ (individual_scores.auth_score)
- SQL injection detected ✅ (individual_scores.http_score)
- Network anomaly detected ✅ (individual_scores.zeroday_score)
```

**Implementation:**
- `individual_scores` JSON field in ThreatEvent preserves all domain scores
- `correlations` field in SOCAgent output preserves correlation notes
- `explanation` field provides unified explanation
- `raw_features` preserves input features

**Status:** **EVIDENCE PRESERVED** - All evidence attached to single event, but not across multiple events.

---

## 17. Confidence Aggregation

### Current Behavior

**Example Scenario:**
```
Network confidence = 0.85
Auth confidence = 0.91
HTTP confidence = 0.88
```

**Implementation:**
- ConfidenceAgent.calculate_confidence() (lines 238-246 in InferenceEngine)
- Calculates `agreement` (model consensus)
- Calculates `confidence_adjustment` (temporal weight)
- Final confidence = `agreement + confidence_adjustment`

**Status:** **CONFIDENCE AGGREGATED** - Weighted combination of model agreement and temporal factors.

---

## 18. Severity Escalation

### Current Behavior

**Scenario:**
```
LOW + MEDIUM + HIGH
```

**Implementation:**
- RiskEngine.calculate_risk() determines severity based on aggregate_score
- No escalation from multiple correlated indicators
- Severity calculated independently per event
- No multi-event severity escalation

**Status:** **PER-EVENT SEVERITY** - No escalation from correlation.

---

## 19. False Positive Correlation Risks

### Identified Risks

**1. Corporate NAT IP**
- **Risk:** Hundreds of users behind one NAT IP
- **Impact:** Failed logins from multiple users = high event rate
- **Current Mitigation:** None
- **Recommendation:** User-based correlation (partially available via user_id)

**2. Vulnerability Scanner**
- **Risk:** Legitimate scanner performs many port scans
- **Impact:** High port scan score, high event rate
- **Current Mitigation:** None
- **Recommendation:** Whitelist known scanner IPs

**3. Web Crawler**
- **Risk:** Legitimate crawler makes many HTTP requests
- **Impact:** High HTTP event rate
- **Current Mitigation:** None
- **Recommendation:** User-agent analysis, rate limiting

**4. Backup Service**
- **Risk:** Large network activity during backups
- **Impact:** High network event rate
- **Current Mitigation:** None
- **Recommendation:** Schedule-based correlation

**5. Redis Key Explosion**
- **Risk:** Attacker-controlled source_ip creates many Redis keys
- **Impact:** Memory exhaustion, DoS
- **Current Mitigation:** TTL on all keys (window_seconds + 3600)
- **Recommendation:** Rate limiting on unique source IPs

**Status:** **RISK IDENTIFIED** - Mitigation required.

---

## 20. Current Architectural Gap

### Assessment

**Current Architecture:**

```
Detection Events
      ↓
ThreatEvent (DB)
      ↓
Score Fusion (SOCAgent + RiskEngine)
      ↓
Correlation Notes (CorrelationAgent)
      ↓
Forensic Chain (AttackChainEngine - post-hoc)
```

**Missing Architecture:**

```
Detection Events
      ↓
ThreatEvent (DB)
      ↓
Correlation Layer ❌ MISSING
      ↓
Incident ❌ MISSING
      ↓
Evidence Aggregation
      ↓
Risk / Severity
```

**Classification:** **B — PARTIALLY CAPABLE**

- Has score/evidence fusion
- Has cross-vector correlation
- Has forensic attack chain reconstruction
- **LACKS real-time incident grouping**
- **LACKS duplicate alert deduplication**
- **LACKS incident_id/correlation_id**

---

## 21. Frontend/SOC Dashboard Audit

### Dashboard Pages

**Available Pages:**
- `/dashboard` - Main dashboard
- `/dashboard/agent` - Agent performance
- `/dashboard/malware` - Malware analysis
- `/dashboard/network` - Network analysis
- `/dashboard/phishing` - Phishing analysis
- `/dashboard/logs` - Event logs
- `/dashboard/admin` - Admin settings

**Display Analysis:**
- **Individual Alerts:** ✅ Displayed in logs
- **Grouped Incidents:** ❌ Not available
- **Attack Chains:** ❌ Not displayed (forensic only)
- **Timelines:** ❌ Not available (DecisionTimeline component exists but not used for correlation)

**Status:** **INDIVIDUAL ALERTS ONLY** - No incident grouping in UI.

---

## 22. Duplication Audit

### Component Overlap Analysis

| Component | Responsibility | Overlap? |
|-----------|----------------|----------|
| CorrelationAgent | Cross-vector correlation | ❌ Unique |
| SOCAgent | Score fusion + orchestration | ❌ Unique |
| RiskEngine | Risk calculation | ❌ Unique |
| TemporalEngine | Temporal state analysis | ❌ Unique |
| AttackChainEngine | Forensic chain reconstruction | ❌ Unique |
| EvidenceChain | Cryptographic integrity | ❌ Unique |
| LateralGraph | Lateral movement detection | ❌ Unique |
| ConfidenceAgent | Confidence calculation | ❌ Unique |
| OrchestrationAgent | Action orchestration | ❌ Unique |

**Status:** **NO DUPLICATION** - Components have distinct responsibilities.

---

## 23. Dataset Requirement

### Question: Can meaningful attack-chain correlation be implemented without a large dataset?

**Answer: YES**

**Reasoning:**

1. **Rule-Based Correlation:**
   - Same source IP + time window = related
   - Same user + time window = related
   - MITRE ATT&CK stage sequence = attack chain

2. **Temporal Correlation:**
   - Event rate analysis (already implemented)
   - Time window clustering (can be implemented with rules)

3. **Entity Correlation:**
   - IP-based graph (already implemented via LateralGraph)
   - User-based graph (can be extended)

4. **No ML Required:**
   - Incident grouping is a deterministic problem
   - Can be solved with rules + temporal windows + entity graphs
   - ML would be for prioritization, not grouping

**Status:** **NO DATASET REQUIRED** - Rules-based approach sufficient.

---

## 24. Performance Considerations

### Current Infrastructure Assessment

**Redis:**
- **Current Usage:** IP-based temporal state, lateral graph state
- **TTL:** All keys have TTL (window_seconds + 3600)
- **Memory Growth:** Bounded by TTL
- **Key Explosion Risk:** Mitigated by TTL

**PostgreSQL:**
- **Current Usage:** ThreatEvent storage, AttackChain storage
- **Query Performance:** Indexed on source_ip, timestamp, request_id
- **Memory Growth:** Linear with event volume
- **Mitigation:** No archival strategy identified

**Incident Grouping Impact:**
- **Additional Storage:** Incident table (minimal overhead)
- **Additional Queries:** Incident grouping queries (can be optimized with indexes)
- **Additional Redis:** Incident state (minimal overhead)

**Status:** **INFRASTRUCTURE READY** - Can handle correlation state.

---

## 25. Security Considerations

### Identified Risks

**1. Attacker-Controlled Source IP**
- **Risk:** Spoofed source IP poisons correlation state
- **Mitigation:** IP reputation scoring, rate limiting

**2. Event Spoofing**
- **Risk:** Attacker floods with fake events
- **Mitigation:** Request validation, rate limiting

**3. Forged Timestamps**
- **Risk:** Attacker manipulates event timing
- **Mitigation:** Use server timestamp, ignore client timestamp

**4. Duplicate Event Flooding**
- **Risk:** Attacker floods with duplicate events
- **Mitigation:** Deduplication logic (currently missing)

**5. Correlation-State Poisoning**
- **Risk:** Attacker manipulates Redis state
- **Mitigation:** TTL, state validation

**6. Redis Key Explosion**
- **Risk:** Attacker creates many unique keys
- **Mitigation:** TTL already implemented, rate limiting needed

**7. Oversized Evidence**
- **Risk:** Large evidence strings cause storage issues
- **Mitigation:** Evidence size limits, compression

**8. Sensitive Evidence Storage**
- **Risk:** PII in evidence fields
- **Mitigation:** Data masking, encryption at rest

**Status:** **RISK IDENTIFIED** - Mitigation strategies available.

---

## 26. Recommended Architecture

### Proposed Minimal Architecture

```
Detection Events
      ↓
ThreatEvent (DB) [existing]
      ↓
Correlation Layer [NEW]
      ├─ Incident Grouping (rules + temporal windows)
      ├─ Duplicate Deduplication
      └─ Entity Clustering
      ↓
Incident [NEW]
      ├─ incident_id (UUID)
      ├─ source_ip
      ├─ user_id
      ├─ time_window
      ├─ event_ids (list)
      ├─ severity
      ├─ status (OPEN, INVESTIGATING, CLOSED)
      └─ assigned_analyst
      ↓
Evidence Aggregation [existing - enhanced]
      ├─ individual_scores [existing]
      ├─ correlations [existing]
      └─ attack_chain [existing - real-time]
      ↓
Risk / Severity [existing]
      ↓
SOCAgent [existing]
      ↓
Analyst Dashboard [existing - enhanced]
```

### Component Reuse

**Reuse Existing Components:**
- TemporalEngine (for temporal windows)
- LateralGraph (for entity clustering)
- AttackChainEngine (for real-time chain building)
- CorrelationAgent (for cross-vector correlation)
- RiskEngine (for severity calculation)
- EvidenceChain (for integrity)

**New Components Required:**
- IncidentManager (incident creation, grouping, lifecycle)
- DeduplicationEngine (duplicate detection)
- IncidentModel (database model)

**Status:** **MINIMAL ARCHITECTURE** - Reuses existing components, adds incident layer.

---

## 27. Implementation Roadmap

### Phase 1: Foundation (P0)

1. **Add Incident Model**
   - Create Incident table in database
   - Add incident_id field to ThreatEvent
   - Add migration script

2. **Implement IncidentManager**
   - Rule-based incident grouping
   - Same source IP + time window = incident
   - Same user + time window = incident

3. **Add Deduplication Logic**
   - Same source + same destination + same attack + time window = deduplicate
   - Configurable deduplication window

**Estimated Effort:** 5-7 days

---

### Phase 2: Enhancement (P1)

4. **Real-Time Attack Chain**
   - Extend AttackChainEngine for real-time chain building
   - Update incident when new stage detected

5. **Entity Clustering**
   - Extend LateralGraph for incident-level clustering
   - User-based incident grouping

6. **Frontend Incident View**
   - Add incident page to dashboard
   - Display grouped events per incident
   - Add incident timeline

**Estimated Effort:** 5-7 days

---

### Phase 3: Hardening (P2)

7. **Security Mitigations**
   - Rate limiting on unique source IPs
   - IP reputation scoring
   - Evidence size limits

8. **Performance Optimization**
   - Add archival strategy for old incidents
   - Optimize incident grouping queries
   - Add Redis caching for incident state

**Estimated Effort:** 3-4 days

**Total Estimated Effort:** 13-18 days

---

## 28. Design Principle Compliance

### Concept Separation Analysis

| Concept | Current Status | Separation |
|---------|----------------|------------|
| DETECTION ("What happened?") | ✅ Implemented | ✅ Separate |
| CORRELATION ("Which events are related?") | ⚠️ Partial (forensic only) | ❌ Mixed with detection |
| INCIDENT ("What should analyst investigate?") | ❌ Missing | N/A |
| RISK ("How dangerous is it?") | ✅ Implemented | ✅ Separate |
| RESPONSE ("What should we do?") | ✅ Implemented | ✅ Separate |

**Status:** **PARTIAL SEPARATION** - Detection, Risk, Response are separate. Correlation and Incident are mixed/missing.

---

## 29. Final Verdict

### Assessment Summary

**Strengths:**
- ✅ Excellent score fusion across 7 detection domains
- ✅ Cross-vector correlation (C2 beaconing, lateral movement, multi-vector)
- ✅ Forensic attack chain reconstruction (MITRE ATT&CK stages)
- ✅ Temporal state management (IP-based sliding windows)
- ✅ Entity correlation (host/user fan-out)
- ✅ Evidence preservation (individual_scores, correlations)
- ✅ Cryptographic integrity (EvidenceChain)

**Gaps:**
- ❌ No incident_id or correlation_id for event grouping
- ❌ No real-time incident creation (only forensic post-hoc)
- ❌ No duplicate alert deduplication
- ❌ No incident lifecycle management
- ❌ Frontend displays individual alerts only
- ❌ No incident timeline in UI

**Classification:** **B — PARTIALLY CAPABLE**

- Has score/evidence fusion
- Has cross-vector correlation
- Has forensic attack chain reconstruction
- **LACKS real-time incident grouping layer**

---

## 30. Final Status

**PHASE 3D STATUS: PARTIALLY READY — CORRELATION FOUNDATION REQUIRED**

CyberAI has strong correlation foundations but requires an incident grouping layer to transform multiple detections into unified incidents for SOC analysts. The recommended architecture is minimal and reuses existing components.

**Next Steps:**
1. Review this audit report
2. Approve Phase 3D implementation roadmap
3. Begin Phase 1: Foundation (Incident model, IncidentManager, DeduplicationEngine)

---

**End of Audit Report**
