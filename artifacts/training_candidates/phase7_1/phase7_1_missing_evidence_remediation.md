# Phase 7.1 — Missing Evidence & Risk Defaults Remediation (`BLK-7-006`, `BLK-7-007`, `BLK-7-008`)

- **Status:** **`RESOLVED`**
- **Files Changed:**
  - `backend/app/agents/soc_agent.py` (`BLK-7-006`): Omitted `auth`/`http` telemetry now emits `{"threat_score": None, "status": "INSUFFICIENT_EVIDENCE"}` instead of fabricated `0.0 CLEAN`.
  - `backend/app/core/risk_engine.py` (`BLK-7-007`): Changed `scores.get(f"{key}_score", 0.0)` to `scores.get(f"{key}_score")` so omitted keys are excluded as unavailable.
  - `backend/app/agents/phishing_agent.py` (`BLK-7-008`): Replaced `.get(k, 0)` with explicit missing-feature check returning `status="INSUFFICIENT_EVIDENCE"`, `url_threat=None`.
  - `backend/tests/test_phase354_remediation.py`: Updated expected renormalized score (`22` → `31`, verifying `auth` & `http` are in `unavailable_signals`).
- **Regression Tests:** `test_soc_agent_missing_auth_and_http_are_insufficient_evidence`, `test_risk_engine_omitted_keys_are_unavailable_not_zero`, `test_risk_engine_explicit_zero_remains_available`, `test_phishing_agent_missing_url_feature_fails_closed`.
