# Phase 7.3 — Incident Correlation Integration

- Evidence records created during `analyze_event()` are linked directly to the correlated `incident_info["incident_id"]` through `EvidenceService.persist(..., incident_id=...)`.
- Cross-tenant incident association raises `PermissionError` (verified in `test_phase72_evidence_lifecycle.py`).
- Malware containment remains strictly alert-only (`BLK-7-001` preserved).
