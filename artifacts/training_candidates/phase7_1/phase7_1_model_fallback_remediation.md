# Phase 7.1 — Model Fallback Remediation (`BLK-7-004`)

- **Status:** **`RESOLVED`**
- **File Changed:** `backend/app/inference_engine.py`
- **Root Cause:** `artifacts/phishing/phishing_url_logistic_v2.pkl` is a `dict` (`['model', 'scaler', 'features']`) with `entropy` at index `3` (vs. index `7` in `phishing_url_scaler_v2.pkl`). Calling `.predict_proba()` directly on the dict raised `AttributeError`.
- **Fix:** Added `resolve_estimator_artifact()`, updated `_get_score_with_escalation()` to unwrap dict artifacts, reorder features to `sec_features`, apply `sec_scaler.transform()`, and return `score: None` / `confidence: None` / `status: "FAIL_SUSPICIOUS"` on fallback errors.
- **Regression Tests:** `test_resolve_estimator_artifact_unwraps_real_fallback_dict`, `test_resolve_estimator_artifact_rejects_invalid_dict`, `test_resolve_estimator_artifact_accepts_bare_estimator`.
