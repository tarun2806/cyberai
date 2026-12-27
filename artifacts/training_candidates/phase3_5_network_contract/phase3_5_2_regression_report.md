# CyberAI — Phase 3.5.2 Regression Report

- **Command:** `python3 -m pytest backend/tests -q --no-cov`
- **Result:** **`283 passed, 3 skipped, 0 failed, 1,129 warnings in 5.13s`**
- **New tests:** `backend/tests/test_phase352_fail_closed_propagation.py` (`7/7` passed)
- **Existing regression caught & fixed during validation:** `test_inference_regression_phishing` surfaced two additional `None`-comparison bugs (`confidence_agent.py:30` and `inference_engine.py:272`), both patched minimally and re-verified green.
- **`git diff --check`:** Clean (exit `0`).
