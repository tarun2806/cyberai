# Phase 3D.2: Incident Management + Analyst Workflow Baseline

**Date:** 2026-08-12  
**Phase:** 3D.2 - Incident Management + Analyst Workflow  
**Status:** BASELINE AUDIT

---

## Executive Summary

Phase 3D.1 successfully implemented the foundational incident correlation layer with Incident model, IncidentManager, and DeduplicationEngine. Phase 3D.2 will build on this foundation to create a usable SOC analyst workflow including lifecycle management, assignment, notes, timeline, and dashboard UI.

**Phase 3D.1 Status:** COMPLETE and ACCEPTED

---

## Current Architecture

### Database Models

**File:** `backend/app/db/models.py`

**Incident Model (Phase 3D.1):**
- `id` (Integer, PK)
- `incident_id` (String, unique, indexed) - Human-readable ID
- `created_at`, `updated_at`, `first_seen`, `last_seen` (DateTime)
- `status` (String, indexed, default="OPEN") - OPEN, INVESTIGATING, CONTAINED, RESOLVED, CLOSED
- `severity` (String, indexed) - LOW, MEDIUM, HIGH, CRITICAL
- `aggregate_score` (Float, indexed) - 0.0-1.0
- `confidence` (Float) - 0.0-1.0
- `source_ip` (String, indexed)
- `user_id` (String, indexed)
- `primary_threat_type` (String) - MALWARE, PHISHING, NETWORK, MULTI_VECTOR
- `event_count` (Integer, default=1, indexed)
- `correlation_reason` (Text)
- `summary` (Text)
- `evidence_hash` (String, indexed)
- Composite indexes: (source_ip, last_seen), (user_id, last_seen), (status, last_seen)

**ThreatEvent Model (Phase 3D.1):**
- `incident_id` (String, indexed, nullable=True) - Links to Incident.incident_id
- All existing fields preserved

**Gaps for Phase 3D.2:**
- Incident lacks `assigned_to` field for analyst assignment
- No IncidentNote model for analyst notes
- No IncidentTimeline model (or view) for timeline events

---

### IncidentManager

**File:** `backend/app/core/incident_manager.py`

**Current Responsibilities:**
- `process_event()` - Process events and determine incident assignment
- `_find_matching_incident()` - Correlation with user strengthening
- `_create_incident()` - Create new incident
- `_update_incident()` - Update existing incident
- `_escalate_severity()` - Severity escalation (MAX of event severities)
- `_extract_threat_type()` - Extract threat type from individual_scores
- `_generate_correlation_reason()` - Human-readable correlation reason
- `_generate_summary()` - Incident summary
- `_compute_evidence_hash()` - Evidence integrity hash

**Gaps for Phase 3D.2:**
- No lifecycle transition validation
- No assignment methods
- No note creation methods
- No timeline generation methods

---

### DeduplicationEngine

**File:** `backend/app/core/deduplication_engine.py`

**Current Responsibilities:**
- `check_duplicate()` - Check if event is duplicate
- `_generate_fingerprint()` - Deterministic fingerprint (source_ip, destination_ip, threat_type, severity, user_id)
- `_check_redis_cache()` - Redis cache check
- `_check_database()` - Database fallback (uses proxy fields)
- `_update_redis_cache()` - Update Redis cache
- `_cache_fingerprint()` - Cache new fingerprint

**Note:** Phase 3D.1 identified that deduplication uses proxy fields (source_ip) instead of stored fingerprint. Phase 3D.2 will evaluate whether to add `fingerprint` column to ThreatEvent.

---

### API Structure

**Directory:** `backend/app/api/`

**Existing APIs:**
- `agent.py` - Agent status and chat
- `analytics.py` - Analytics endpoints
- `decision.py` - Decision management
- `forensics.py` - Forensic analysis
- `health.py` - Health check
- `malware.py` - Malware analysis
- `network.py` - Network analysis
- `phishing.py` - Phishing analysis
- `scenarios.py` - Scenario management
- `user_settings.py` - User settings

**API Convention (from network.py):**
```python
router = APIRouter()
@router.get("/status", dependencies=[Depends(require_viewer)])
@router.post("/analyze", dependencies=[Depends(require_analyst)])
```

**Gaps for Phase 3D.2:**
- No incident.py API file
- No incident endpoints

---

### Authentication & RBAC

**File:** `backend/app/security/firebase_auth.py`

**Current Implementation:**
- Firebase ID token verification
- FirebaseAuthMiddleware for token validation
- User context attached to request.state.user
- Public paths: /docs, /openapi.json, /redoc, /health, /api/health
- WebSocket bypass (upgrade header)

**File:** `backend/app/security/rbac.py`

**Current Implementation:**
- Roles: ADMIN, ANALYST, VIEWER, AGENT
- Role hierarchy: ADMIN > ANALYST > VIEWER, AGENT
- Role mappings loaded from system.yaml
- Dependencies: `require_admin`, `require_analyst`, `require_viewer`, `require_agent`
- `require_roles()` for custom role checks

**User Identity:**
- Firebase email used for role lookup
- Role stored in system.yaml rbac.users section
- User context: uid, email, verified, provider

**Gaps for Phase 3D.2:**
- None - existing auth/RBAC sufficient for incident management

---

### Frontend API Wrapper

**File:** `frontend/lib/api.ts`

**Current Implementation:**
- `getAuthToken()` - Get Firebase ID token
- `authFetch()` - Authenticated fetch wrapper
- `apiGet<T>()` - GET with auth
- `apiPost<T>()` - POST with auth
- `apiPut<T>()` - PUT with auth
- `apiPostFormData<T>()` - FormData upload with auth
- API_BASE_URL from environment

**Gaps for Phase 3D.2:**
- No incident-specific API methods

---

### Frontend Types

**File:** `frontend/lib/types/api.ts`

**Current Types:**
- ApiResponse<T>
- PhishingScanRequest/Response
- MalwareScanResponse
- NetworkAnalyzeRequest/Response
- ProfileData, SecuritySettings, NotificationPreferences
- DashboardStats
- ChatRequest/Response
- ApiError

**Gaps for Phase 3D.2:**
- No incident types

---

### Frontend Contexts

**File:** `frontend/contexts/AuthContext.tsx`

**Current Implementation:**
- User authentication state
- User profile from Firestore
- Admin detection (SUPER_ADMIN_EMAILS list)
- Role stored in localStorage
- `useAuth()` hook

**File:** `frontend/contexts/SocketContext.tsx`

**Current Implementation:**
- WebSocket connection to `/ws/threat-stream`
- Token passed via Sec-WebSocket-Protocol
- Reconnection with exponential backoff
- Stream buffer (last 100 events)
- `useSocket()` hook

**File:** `frontend/contexts/ToastContext.tsx`

**Current Implementation:**
- Toast notifications
- Types: success, error, warning, info
- `useToast()` hook

**Gaps for Phase 3D.2:**
- None - existing contexts sufficient

---

### Frontend Dashboard

**File:** `frontend/app/dashboard/page.tsx`

**Current Implementation:**
- Stat cards with motion animations
- Pie chart and area chart (recharts)
- Fetches from `/api/agent/status` and `/api/history`
- WebSocket integration for real-time updates
- ForensicBadge component

**Gaps for Phase 3D.2:**
- No incident dashboard page
- No incident detail page

---

### Frontend Components

**Directory:** `frontend/components/`

**Existing Components:**
- AuthGuard.tsx - Authentication guard
- CounterfactualSimulator.tsx - Counterfactual analysis
- DecisionTimeline.tsx - Decision timeline
- ErrorBoundary.tsx - Error boundary
- ForensicBadge.tsx - Forensic badge
- OrchestratorModal.tsx - Orchestrator modal
- Sidebar.tsx - Navigation sidebar
- TopBar.tsx - Top navigation bar
- ui/ - UI components (likely shadcn/ui)

**Gaps for Phase 3D.2:**
- No incident-specific components

---

### EvidenceChain

**File:** `backend/app/core/evidence_chain.py`

**Current Implementation:**
- `calculate_event_hash()` - SHA-256 hash for threat events
- `calculate_chain_seal()` - Hash for attack chains
- `verify_event_integrity()` - Verify forensic integrity

**Gaps for Phase 3D.2:**
- None - existing evidence chain sufficient

---

### AttackChainEngine

**File:** `backend/app/core/attack_chain_engine.py`

**Current Implementation:**
- `reconstruct()` - Reconstruct attack chain from historical events
- MITRE ATT&CK stage mapping
- Narrative generation
- Confidence calculation

**Gaps for Phase 3D.2:**
- None - existing attack chain sufficient for incident detail

---

### CorrelationAgent

**File:** `backend/app/agents/correlation_agent.py`

**Current Implementation:**
- Cross-vector correlation analysis
- Model disagreement detection
- C2 beaconing correlation
- Lateral movement analysis
- Multi-vector attack detection
- Attack chain narrative enrichment

**Gaps for Phase 3D.2:**
- None - existing correlation sufficient

---

### RiskEngine

**File:** `backend/app/core/risk_engine.py`

**Current Implementation:**
- Weighted aggregate risk score calculation
- Severity determination based on thresholds
- Configurable weights from models.yaml

**Gaps for Phase 3D.2:**
- None - existing risk engine sufficient

---

### Configuration

**File:** `backend/app/config/thresholds.yaml`

**Current Incident Configuration (Phase 3D.1):**
```yaml
incident:
  correlation_window_seconds: 900
  deduplication_window_seconds: 300
  max_events_per_incident: 1000
  max_incident_age_seconds: 86400
```

**Gaps for Phase 3D.2:**
- May need lifecycle transition rules
- May need assignment rules

---

### InferenceEngine Integration

**File:** `backend/app/inference_engine.py`

**Current Integration (Phase 3D.1):**
```python
# Phase 3D.1: Incident Correlation
self.incident_manager = IncidentManager()
self.deduplication_engine = DeduplicationEngine()
```

**Integration Point (analyze_event method):**
```python
# After save_threat_event(db, result)
duplicate_check = self.deduplication_engine.check_duplicate(result, db)
if not duplicate_check["is_duplicate"]:
    incident_info = self.incident_manager.process_event(result, db)
    result["incident"] = {...}
```

**Gaps for Phase 3D.2:**
- None - existing integration sufficient

---

## Integration Points for Phase 3D.2

### Backend Integration Points

1. **New API File:** `backend/app/api/incident.py`
   - Follow existing API structure (network.py pattern)
   - Use existing dependencies (get_db, require_analyst, require_viewer)
   - Use existing audit metadata pattern

2. **IncidentManager Extensions:** `backend/app/core/incident_manager.py`
   - Add lifecycle transition validation methods
   - Add assignment methods
   - Add timeline generation methods

3. **Database Models:** `backend/app/db/models.py`
   - Add `assigned_to` to Incident model
   - Add IncidentNote model
   - Add indexes for new fields

4. **Schemas:** `backend/app/schemas.py`
   - Add incident request/response schemas
   - Add incident note schemas
   - Add timeline schemas

### Frontend Integration Points

1. **New API Methods:** `frontend/lib/api.ts`
   - Add incident-specific API methods
   - Follow existing pattern (apiGet, apiPost, apiPut)

2. **New Types:** `frontend/lib/types/api.ts`
   - Add incident types
   - Add timeline types
   - Add note types

3. **New Pages:** `frontend/app/dashboard/incidents/`
   - Incident list page
   - Incident detail page

4. **New Components:** `frontend/components/`
   - Incident table component
   - Incident timeline component
   - Incident note component

5. **Sidebar Extension:** `frontend/components/Sidebar.tsx`
   - Add "Incidents" navigation item

---

## Existing Design System

### Colors
- Cyan, Indigo, Emerald, Red, Orange, Amber
- Slate for backgrounds/borders
- Tailwind CSS classes

### Components
- Stat cards with motion animations
- Recharts for data visualization
- Lucide icons
- Framer Motion for animations
- shadcn/ui components

### Patterns
- Loading states
- Error states
- Empty states
- Toast notifications
- WebSocket real-time updates

---

## WebSocket Infrastructure

**Current Implementation:**
- Endpoint: `/ws/threat-stream`
- Token via Sec-WebSocket-Protocol
- Reconnection with exponential backoff
- Stream buffer (last 100 events)
- Context: SocketContext

**Phase 3D.2 Consideration:**
- Can extend existing WebSocket for incident updates
- Events: incident.created, incident.updated, incident.status_changed, incident.assigned
- Must keep messages bounded (no sensitive raw payloads)

---

## Audit Logging

**Existing Implementation:**
- AuditLog model in models.py
- Auditor class in core/audit_logger.py
- Used in InferenceEngine for event persistence

**Phase 3D.2 Requirement:**
- Log incident status changes
- Log incident assignments
- Log analyst note creation
- Use existing audit logger

---

## Database Migration

**Existing:**
- No Alembic migrations directory found in audit

**Phase 3D.2 Requirement:**
- Create proper Alembic migration for schema changes
- Must upgrade cleanly
- Must downgrade cleanly where practical
- Preserve existing data

---

## Known Limitations from Phase 3D.1

1. ThreatEvent.incident_id is populated in response but not retroactively updated in database
2. Deduplication uses proxy fields (source_ip) instead of stored fingerprint
3. No incident lifecycle management UI
4. No incident assignment API
5. No incident history/timeline view

---

## Security Considerations

**Existing:**
- Firebase authentication
- RBAC with role hierarchy
- Audit logging
- Evidence integrity hashing

**Phase 3D.2 Requirements:**
- All incident endpoints must respect existing authentication
- Analyst operations must not be public
- Audit all analyst actions
- Prevent XSS in analyst notes
- Parameterized queries for filtering
- Bounded pagination

---

## Performance Considerations

**Existing:**
- Composite indexes on Incident model
- Redis caching for deduplication
- Bounded correlation windows

**Phase 3D.2 Requirements:**
- Verify indexes for new queries (assigned_to, etc.)
- Bounded pagination
- No full table scans

---

## Summary

Phase 3D.1 successfully implemented the foundational incident correlation layer. Phase 3D.2 will build on this foundation to create a usable SOC analyst workflow. The existing architecture provides:

- Solid authentication/RBAC foundation
- Consistent API patterns to follow
- Frontend design system and components
- WebSocket infrastructure for real-time updates
- Audit logging framework
- Evidence integrity mechanisms

**Next Steps:**
1. Implement incident lifecycle management
2. Add incident assignment
3. Create analyst notes
4. Build incident timeline
5. Create incident API endpoints
6. Build incident dashboard UI
7. Build incident detail page
8. Integrate real-time updates
9. Add comprehensive tests
10. Perform security testing
11. Full regression
12. Create implementation report

---

**Baseline Status:** COMPLETE
