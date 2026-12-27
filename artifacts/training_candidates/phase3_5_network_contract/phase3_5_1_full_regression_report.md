# CyberAI — Phase 3.5.1 Full Regression Report

- **Command:** `python3 -m pytest backend/tests -q --no-cov`
- **Result:** **`276 passed, 3 skipped, 0 failed, 1,128 warnings in 5.49s`**
- **Skipped:** `3` tests in `backend/tests/test_model_evaluation.py` (pre-existing skips).
- **Focused network validation tests:** `19/19` passed in `test_network_feature_validation.py`.
- **Existing network model tests:** `17/17` passed in `test_network_model.py`.
- **`git diff --check`:** Clean (exit `0`, no whitespace/conflict issues).
- **Note:** Existing unit tests did **not** exercise `SOCAgent.analyze_full_spectrum()` or `POST /api/network/analyze` with an `invalid_input` return from `NetworkAgent.decide()`, which is why the caller `None` defect above was caught by static inspection rather than pytest.
