# CyberAI — Phase 3.5.2 SOC Invalid-Input Propagation

- **Files updated:**
  - `backend/app/agents/soc_agent.py`: detects `status == "invalid_input"`, sets `analysis_available = False` / `risk_contribution = None`, passes `None` (never `0.0`) into fusion, sets `status` to `PARTIAL_ANALYSIS` / `INSUFFICIENT_EVIDENCE`, and strictly blocks invalid/null network or malware results in `_authorize_actions()`.
  - `backend/app/core/risk_engine.py`: availability-aware `calculate_risk()` excludes `None` signals, tracks `available_signals` / `unavailable_signals`, renormalizes over available weight, and returns `aggregate_score = None`, `severity = "INSUFFICIENT_EVIDENCE"`, `is_actionable = False` when all signals are unavailable.
  - `backend/app/agents/correlation_agent.py`: guards all numeric comparisons against `None` and guards `chain_data.get('narrative')` against `None`.
  - `backend/app/agents/confidence_agent.py`: skips `None` signals when filtering `active_signals`.
  - `backend/app/inference_engine.py`: filters `None` values before `max(valid_scores.values())` (caught by `test_inference_regression_phishing`!).
