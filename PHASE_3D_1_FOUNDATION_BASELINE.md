# Phase 3D.1: Incident Correlation Foundation Baseline

**Date:** 2026-08-12  
**Purpose:** Read-only baseline inspection before incident correlation implementation

---

## Current ThreatEvent Schema

**Table:** `threat_events`

**Fields:**
- `id` (Integer, PK, indexed) - Primary key
- `timestamp` (DateTime, indexed) - Event timestamp
- `threat_score` (Integer, indexed) - 0-100 threat score
- `severity` (String, indexed) - LOW/MEDIUM/HIGH/CRITICAL/SUSPICIOUS
- `action` (String) - Recommended action
- `explanation` (Text) - Explanation text

**Core Threat Context:**
- `source_ip` (String, indexed) - Source IP address
- `destination_ip` (String) - Destination IP address
- `threat_type` (String) - Detection type (e.g., MALWARE, PHISHING)
- `confidence` (Float) - 0.0-1.0 confidence
- `temporal_risk` (String) - Temporal risk assessment

**Audit & Tracing:**
- `initiated_by_user` (String, indexed) - User who initiated
- `initiated_by_role` (String, indexed) - User role
- `explanation_type` (String) - FAST/SHAP
- `model_versions_used` (JSON) - Model versions
- `endpoint_used` (String) - API endpoint
- `request_id` (String, indexed) - Request tracing ID

**Complex Intelligence Data:**
- `individual_scores` (JSON) - Per-domain scores
- `temporal_data` (JSON) - Temporal analysis results
- `agent_decision` (JSON) - Agent decision metadata
- `response_action` (JSON) - Response action details
- `raw_features` (JSON) - Raw feature values

**Forensic Integrity Fields:**
- `previous_hash` (String, indexed) - Previous event hash
- `event_hash` (String, indexed) - Current event hash

**Human-in-the-Loop Accountability:**
- `decision_source` (String) - AI/HUMAN/HYBRID
- `decision_owner_id` (String) - Human reviewer ID
- `decision_timestamp` (DateTime) - Human decision time
- `attestation_signature` (String) - Cryptographic signature
- `policy_snapshot` (JSON) - Policy at decision time

**Confidence & Governance:**
- `ai_confidence` (Float) - 0.0-1.0 AI confidence
- `human_confidence` (Float, nullable) - 0.0-1.0 human confidence
- `confidence_basis` (JSON) - Confidence metadata

**Missing Fields:**
- `incident_id` - NOT PRESENT (this is the gap)
- `correlation_id` - NOT PRESENT

---

## Current AttackChain Schema

**Table:** `attack_chains`

**Fields:**
- `id` (Integer, PK, indexed) - Primary key
- `source_ip` (String, indexed) - Source IP
- `user_id` (String, indexed) - User ID
- `narrative` (Text) - Attack chain narrative
- `chain_data` (JSON) - Event stages
- `confidence` (Float) - Chain confidence
- `timestamp` (DateTime, indexed) - Creation timestamp
- `status` (String) - FINALIZED/PARTIAL
- `chain_hash` (String, indexed) - Forensic hash

**Purpose:** Forensic post-hoc attack chain reconstruction (MITRE ATT&CK stages)

**Current Limitation:** Not integrated with real-time incident grouping

---

## Current Persistence Flow

**Location:** `inference_engine.py`, `analyze_event()` method (lines 156-374)

**Flow:**
1. Receive request_data
2. Pre-process temporal & beaconing context
3. Attack chain reconstruction (forensic)
4. SOCAgent full-spectrum analysis
5. Temporal context update (State Engine)
6. Temporal analysis (read-only)
7. Final meta-decision (orchestration)
8. Explainable AI (XAI)
9. Global state update (Redis)
10. Audit logging
11. **Persistence** at line 370: `save_threat_event(db, result)`

**Integration Point:** After line 370 (after ThreatEvent persistence) is where IncidentManager should run.

---

## Current Event Lifecycle

**Current State:** One event per API request

**Lifecycle:**
1. API request → InferenceEngine.analyze_event()
2. Detection agents analyze
3. SOCAgent fuses scores
4. RiskEngine calculates risk
5. ThreatEvent persisted to database
6. Response returned to client

**Missing:**
- No incident grouping
- No event-to-incident association
- No incident lifecycle management
- No multi-event aggregation

---

## Current Redis State

**Namespaces:**

**TemporalEngine:**
- `cyberai:temporal:{source_ip}` - Sliding window event data
- `cyberai:temporal:{source_ip}:{dest_ip}` - Destination-specific temporal data
- TTL: Configured (default 60s window + buffer)

**LateralGraph:**
- `cyberai:network:portscan:ports:{source_ip}` - Vertical scan tracking
- `cyberai:network:portscan:hosts:{source_ip}:{dest_port}` - Horizontal scan tracking
- TTL: Configured (window + 120s buffer)

**StateEngine:**
- System-wide DEFCON/state tracking
- Not per-incident

**Missing:**
- No incident-specific Redis state
- No active incident lookup cache
- No deduplication fingerprint cache

---

## Current Correlation Logic

**CorrelationAgent** (`agents/correlation_agent.py`):
- Cross-vector correlation (model disagreements, C2 beaconing)
- Lateral movement detection
- Multi-vector attack detection
- Attack chain narrative enrichment
- Zero-Day agreement/conflict detection
- **Does NOT create incidents**

**TemporalEngine** (`core/temporal_engine.py`):
- Sliding window temporal state
- C2 beaconing detection
- Temporal behavior analysis
- **Does NOT create incidents**

**LateralGraph** (`core/lateral_graph.py`):
- Host-to-host activity tracking
- User-to-host activity tracking
- Lateral movement detection
- **Does NOT create incidents**

**AttackChainEngine** (`core/attack_chain_engine.py`):
- Forensic post-hoc attack chain reconstruction
- MITRE ATT&CK stage mapping
- **Does NOT create incidents**

**Gap:** No component creates real-time incidents for analyst investigation

---

## Current request_id Behavior

**Purpose:** Request tracing for debugging and audit

**Usage:**
- Traces a single API request through the system
- Stored in ThreatEvent for audit trail
- Used for debugging and troubleshooting

**Limitation:** NOT for incident grouping

**Distinction Needed:**
- `request_id` = one API request (tracing)
- `event_id` = one persisted event (database PK)
- `incident_id` = one analyst investigation (grouping) - MISSING

---

## Current session_id Behavior

**Table:** `user_sessions`

**Fields:**
- `session_id` (String, unique, indexed)
- `user_id` (String, indexed)
- `ip_address` (String)
- `user_agent` (String)
- `last_activity` (DateTime)
- `expires_at` (DateTime)
- `is_active` (Boolean)

**Purpose:** User session management for authentication

**Limitation:** NOT for incident grouping

---

## Existing Indexes

**ThreatEvent:**
- `id` (PK)
- `timestamp` (indexed)
- `threat_score` (indexed)
- `severity` (indexed)
- `source_ip` (indexed)
- `initiated_by_user` (indexed)
- `initiated_by_role` (indexed)
- `request_id` (indexed)
- `previous_hash` (indexed)
- `event_hash` (indexed)

**AttackChain:**
- `id` (PK)
- `source_ip` (indexed)
- `user_id` (indexed)
- `timestamp` (indexed)
- `chain_hash` (indexed)

**Missing for Incident Correlation:**
- `incident_id` index (doesn't exist yet)
- Composite index on `(source_ip, created_at)` for correlation lookup
- Composite index on `(user_id, created_at)` for correlation lookup

---

## Existing API Contracts

**Request:** `AnalysisRequest` (schemas.py)
- network: NetworkEvent
- phishing: PhishingEvent
- malware_features: Dict
- auth: AuthEvent
- http: HTTPEvent
- label: str (demo)
- explain_mode: str

**Response:** `ThreatAnalysisResponse` (schemas.py)
- threat_score: int
- severity: str
- action: str
- explanation: Any
- individual_scores: Dict
- timestamp: str
- confidence: float
- temporal: Dict
- deep_explanation: Any
- response_action: Dict
- agent_decision: Dict
- request_id: str
- user_email: str
- model_versions_used: Dict
- attack_chain: Dict

**Missing in Response:**
- incident_id
- incident_status
- incident_severity
- incident_event_count
- is_new_incident flag

---

## Exact Integration Point

**File:** `inference_engine.py`
**Method:** `analyze_event()`
**Line:** After line 370 (after `save_threat_event(db, result)`)

**Proposed Flow:**
```python
# Current (line 370):
save_threat_event(db, result)

# Proposed addition:
if not shadow_mode and db:
    # Deduplication check
    is_duplicate = deduplication_engine.check_duplicate(result)
    
    if not is_duplicate:
        # Incident correlation
        incident = incident_manager.process_event(result)
        
        # Add incident info to response
        result["incident"] = {
            "incident_id": incident.incident_id,
            "status": incident.status,
            "severity": incident.severity,
            "event_count": incident.event_count,
            "is_new": incident.is_new,
            "aggregate_score": incident.aggregate_score
        }
    else:
        result["incident"] = {
            "incident_id": None,
            "status": "DUPLICATE",
            "is_duplicate": True
        }
```

---

## Current Configuration

**File:** `thresholds.yaml`

**Existing Sections:**
- severity_levels
- model_thresholds
- temporal (window_seconds: 60)
- network (port_scan thresholds)
- authentication (brute_force, password spray)
- confidence
- orchestration

**Missing:**
- incident section (correlation_window, deduplication_window, etc.)

---

## Summary of Baseline Gaps

| Component | Current State | Gap |
|-----------|---------------|-----|
| Incident Model | Does not exist | Need Incident table |
| ThreatEvent.incident_id | Does not exist | Need nullable column |
| Correlation ID | Does not exist | May need for correlation operations |
| IncidentManager | Does not exist | Need core component |
| DeduplicationEngine | Does not exist | Need deduplication component |
| Incident Configuration | Does not exist | Need config section |
| Redis Incident State | Does not exist | May need for performance |
| API Response | No incident info | Need backward-compatible addition |
| Correlation Rules | None in real-time | Need deterministic rules |
| Incident Lifecycle | Does not exist | Need status transitions |

**Status:** BASELINE DOCUMENTED - Ready for implementation

---

## Correlation ID Assessment (Step 3)

**Decision:** correlation_id NOT required for Phase 3D.1

**Rationale:**
- `request_id` = request tracing (existing)
- `event_id` (id) = persisted event (existing)
- `incident_id` = analyst investigation (added in Step 2)
- `correlation_id` = logical correlation operation/window (NOT NEEDED)

**Why correlation_id is not needed:**
1. IncidentManager performs correlation implicitly when deciding whether to attach an event to an incident
2. The incident_id itself represents the correlation grouping
3. No explicit correlation operation tracking is required for the minimal foundation
4. TemporalEngine already handles temporal windowing separately
5. Adding correlation_id would introduce complexity without clear benefit in Phase 3D.1

**Future Consideration:**
If Phase 3D.2 requires explicit correlation operation tracking (e.g., for debugging correlation decisions or multi-stage correlation pipelines), correlation_id can be added then.

**Identifier Summary:**
- `request_id` - Request tracing (existing)
- `id` - Event primary key (existing)
- `incident_id` - Incident grouping (added)
- `correlation_id` - NOT IMPLEMENTED (deferred)
