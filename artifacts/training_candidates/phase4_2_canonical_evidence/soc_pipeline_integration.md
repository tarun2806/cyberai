# CyberAI — Phase 4.2 SOC Pipeline Integration

- **Updated:** `backend/app/agents/soc_agent.py` (minimal additive integration, +12 lines).
- Emits `"canonical_evidence": [net_ev, mal_ev, phish_ev]` (JSON-serialized via `.model_dump(mode="json")`) alongside existing `domain_results`.
- Preserves 100% of existing `RiskEngine`, `ConfidenceAgent`, `CorrelationAgent`, `_authorize_actions()`, and Phase 3.5 / 4.1.2 fail-closed semantics.
- No cross-module correlation rules or incident grouping added in Phase 4.2.
