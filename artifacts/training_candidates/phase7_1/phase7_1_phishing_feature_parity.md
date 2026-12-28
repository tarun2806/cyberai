# Phase 7.1 — Phishing URL Feature Parity (`BLK-7-003`)

- **Status:** **`RESOLVED`**
- **Files Changed:** `backend/app/inference_engine.py`, `backend/app/agents/phishing_agent.py`
- **Root Cause:** `InferenceEngine._extract_url_features_v2()` computed raw counts (`url.count(...)`), while `PhishingAgent._extract_url_features()` computed binary `0/1` flags.
- **Fix:** Unified `_extract_url_features_v2()` to use canonical binary `0/1` flags matching `PhishingAgent._extract_url_features()` and `phishing_url_scaler_v2.pkl`.
- **Regression Tests:** `test_url_feature_extractors_match_exactly` (scheme-present and scheme-less URLs with repeated special characters).
