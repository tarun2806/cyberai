# Phase 8 — Phishing URL Model Quality

- **Classification:** `PASS` (Parity fixed in Phase 7.1) / `BLOCKED` (Generalization to scheme-less URLs)
- Feature parity unified across `PhishingAgent._extract_url_features()` and `InferenceEngine._extract_url_features_v2()` (binary `0/1` flags).
- Dict-packaged fallback `phishing_url_logistic_v2.pkl` safely unwrapped with feature reordering (`entropy` index `3` vs. `7`).
- Phase 3/3.2 benchmarks preserved: `core8_lightgbm` (Val `82.10%`, Ext `58.06%`, AUC `0.790`), `fe24_xgboost` (Val `99.84%`, Ext `49.46%` due to `is_https` scheme shift).
