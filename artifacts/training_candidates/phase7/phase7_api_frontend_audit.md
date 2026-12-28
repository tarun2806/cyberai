# Phase 7 — API, Frontend & Audit-Trail Audit

## End-to-End Trace
`Input → Validation → Model → SOCAgent.analyze_full_spectrum() → CanonicalEvidence (in-memory JSON) → RiskEngine / CorrelationAgent → IncidentManager → ThreatEvent / Incident DB → REST API → Frontend`

## Verified Integration Points
- `backend/app/api/network.py` (lines 65–66, 79–80): Propagates `model_version` and `feature_contract_version` on structured responses.
- `backend/app/db/models.py` (line 58) & `backend/app/db/crud.py` (line 33): Persists `model_versions_used` JSON on `ThreatEvent`.
- `backend/app/schemas.py` (line 77): Exposes `model_versions_used: Optional[Dict[str, str]]`.
- `frontend/lib/types/api.ts` (lines 67–68): Declares optional `model_version` and `feature_contract_version`.
- Multi-tenant isolation, RBAC, and WebSocket room checks remain intact.

## Verified Gaps
1. **MEDIUM — `canonical_evidence` Not Persisted or Displayed:** `SOCAgent.analyze_full_spectrum()` emits `canonical_evidence` in its return payload, but neither `ThreatEvent`/`Incident` tables nor any frontend component stores or renders full `CanonicalEvidence` provenance (`evidence_id`, `model_name`, `feature_contract_version`, `adapter`, `validation_errors`).
2. **LOW — Audit Log Attribution:** Audit entries do not link directly to a persisted `evidence_id`.
