# Phase 8 — Production Model Inventory

- **Classification:** `PASS` (Integrity verified; `0` artifacts modified)
- `phishing_url_xgboost_v2.pkl` (`XGBClassifier`, 8 feat) + `phishing_url_scaler_v2.pkl`
- `phishing_email_logistic_v2.pkl` (`LogisticRegression`, 41 feat) + `phishing_email_tfidf_v2.pkl` (`41` words)
- `malware_lightgbm_2026_08.pkl` (`LGBMClassifier`, 2,381 feat, EMBER-2018) + `malware_scaler_2026_08.pkl`
- `network_isolation_forest_2026_08_12.pkl` (`IsolationForest`, 78 feat) + `network_scaler_2026_08_12.pkl`
- `zeroday_isolation_forest_v2.pkl` (78 feat) + `zeroday_scaler_v2.pkl`
- All `27/27` manifest SHA-256 hashes match.
