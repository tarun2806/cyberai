# Phase 7.1 — Network Failure Semantics (`BLK-7-005`)

- **Status:** **`RESOLVED`**
- **Files Changed:** `backend/app/agents/network_agent.py`, `backend/tests/test_network_model.py`
- **Root Cause:** Missing model/scaler returned numeric `threat_score=0.5`, `zeroday_score=0.5`, `confidence=0.0` alongside `FAIL_SUSPICIOUS`.
- **Fix:** Changed missing-model/scaler return to `threat_score=None`, `zeroday_score=None`, `confidence=None`, `status="FAIL_SUSPICIOUS"`, preserving `model_version` and `feature_contract_version`.
- **Regression Tests:** `test_network_missing_model_returns_none_scores` + updated `test_agent_fallback_on_missing_model`.
