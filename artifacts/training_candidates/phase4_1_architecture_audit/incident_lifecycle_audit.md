# CyberAI — Phase 4.1 Incident Lifecycle Audit

- **Implemented states (`backend/app/db/models.py:166`):** `OPEN`, `INVESTIGATING`, `CONTAINED`, `RESOLVED`, `CLOSED` (indexed via `ix_incident_status_last_seen`).
- **Existing reusable assets:** `Incident`, `IncidentNote`, `AttackChain`, `SOARAction`, `incident_manager.py`, `deduplication_engine.py`, `evidence_chain.py`, `incident_search.py`, `forensic_export.py`.
- **Missing lifecycle states & fields (proposed):** `NEW`, `REOPENED`, `FALSE_POSITIVE`, `DUPLICATE`, explicit `tenant_id`, and strict state-transition enforcement table (e.g., disallow `CLOSED → CONTAINED` without `REOPENED`).
