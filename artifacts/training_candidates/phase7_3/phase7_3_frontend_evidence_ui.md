# Phase 7.3 — Frontend Evidence UI Integration

- **File Modified:** `frontend/components/incidents/IncidentEvidence.tsx`
- Renders persisted **Canonical Detection Evidence** via `api.getIncidentCanonicalEvidence(activeTenant.tenant_id, incidentId)` alongside the existing `ThreatEvent` forensic panel.
- Displays: module, status badge (`COMPLETE`, `PARTIAL_ANALYSIS`, `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, `DEGRADED`, `FAIL_SUSPICIOUS`, `INFERENCE_FAILED`), evidence ID, verdict, confidence (`N/A` when `null`, never `0%`), model name/version, observed timestamp, and explanation.
- Handles loading, empty, error, missing confidence, and multiple records cleanly.
- Verified by `tsc --noEmit` (`exit 0`) and Vitest (`6/6 passed`).
