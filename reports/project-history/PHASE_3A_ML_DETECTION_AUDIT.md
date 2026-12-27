# CyberAI Phase 3A — ML & Detection Baseline Audit

## Executive Summary

The CyberAI machine learning and detection pipeline is currently in a fragmented state. While basic anomaly detection, phishing, and malware classification models exist and are connected to the runtime, they suffer from severe data preprocessing mismatches, hardcoded confidence scores, and incomplete architectural integration. Several advanced models (CNNs, LSTMs, and Zero-Day Ensembles) are trained and saved as artifacts but are entirely disconnected from the actual production inference path. Furthermore, the multi-agent fusion relies heavily on arbitrary rules rather than genuine probability calibration.

---

## 1. Active Models

| Model | File | Algorithm | Purpose | Input Features | Preprocessor | Used At Runtime | Training Script |
| ----- | ---- | --------- | ------- | -------------- | ------------ | --------------- | --------------- |
| `network_isolation_forest_v2` | `network_isolation_forest_v2.pkl` | Isolation Forest | Network Anomaly | 78 standard CIC-IDS numeric features | `network_scaler_v2.pkl` | YES | `train_network_v2.py` |
| `malware_xgboost_v2` | `malware_xgboost_v2.pkl` | LightGBM | Static Malware Analysis | 1024 numeric static features (EMBER baseline subset) | `malware_scaler_v2.pkl` | YES | `train_malware_v2.py` |
| `phishing_url_v2` | `phishing_url_xgboost_v2.pkl` | XGBoost | URL Phishing | 8 custom lexical features | `phishing_url_scaler_v2.pkl` | YES | `train_phishing_url_v2.py` |
| `phishing_email_v2` | `phishing_email_logistic_v2.pkl` | Logistic Regression | Email Phishing | Text vectorization | `phishing_email_tfidf_v2.pkl` | YES | `train_phishing_email_v2.py` (assumed based on artifacts) |
| `zeroday_isolation_forest_v2` | `zeroday_isolation_forest_v2.pkl` | Isolation Forest | Zero-Day Outliers | 78 numeric features | `zeroday_scaler_v2.pkl` | NO | `zeroday_ensemble_v2.py` |
| `network_lstm_v2` | `network_lstm_v2.h5` | LSTM | Temporal Anomalies | 10-step sequence (78 features) | `network_scaler_v2.pkl` | NO | `train_network_v2.py` |
| `phishing_url_cnn_v2` | `phishing_url_cnn_v2.h5` | CNN | Char-level URL Phishing | 200-char encoded string | None | NO | `train_phishing_url_v2.py` |

---

## 2. Model Loader

`backend/app/model_loader.py` actively eager-loads models during startup.

| Model | Config Path | Actual File | Loads? | Runtime Used? | Status |
| ----- | ----------- | ----------- | ------ | ------------- | ------ |
| `network_isolation_forest_v2` | `network_isolation_forest_v2` | `network_isolation_forest_v2.pkl` | YES | YES | ACTIVE |
| `malware_xgboost_v2` | `malware_xgboost_v2` | `malware_xgboost_v2.pkl` | YES | YES | ACTIVE |
| `phishing_url_v2` | `phishing_url_v2` | `phishing_url_xgboost_v2.pkl` | YES | YES | ACTIVE |
| `phishing_email_v2` | `phishing_email_v2` | `phishing_email_logistic_v2.pkl` | YES | YES | ACTIVE |
| `zeroday_autoencoder` | `zeroday_autoencoder` | `zeroday_autoencoder.pkl` | YES | NO | DISCONNECTED |
| `network_xgboost_v2` | `network_xgboost_v2` | `network_xgboost_v2.pkl` | YES | NO | FALLBACK ONLY |

**Loader Integrity Note:** The loader explicitly falls back to returning 0.5 (SUSPICIOUS) if a model file fails to load.

---

## 3. Feature Compatibility

| Model | Training Features | Runtime Features | Same Order? | Same Count? | Same Meaning? |
| ----- | ----------------- | ---------------- | ----------- | ----------- | ------------- |
| `phishing_url_v2` | 8 features (`url_length`, `digit_count`, `special_count`, `has_at`, `has_dash`, `has_dot`, `has_double_slash`, `entropy`) | 7 features (`has_double_slash` is missing from `PhishingAgent._extract_url_features`) | NO | NO (8 vs 7) | NO |
| `network_isolation_forest_v2` | 78 columns (Drops `label`, `timestamp`, `source_ip`, `dest_ip`) | Arbitrary dictionary converted to DataFrame `np.number` types | UNKNOWN | UNKNOWN | NO |
| `malware_xgboost_v2` | Dropped `label`, `sha256`. 1024 static subset. | `raw_data.get("malware_features")` | UNKNOWN | UNKNOWN | UNKNOWN |

---

## 4. Scaler/Preprocessor Compatibility

| Model | Training Preprocessing | Saved Scaler/Vectorizer | Runtime Preprocessing | Correct? |
| ----- | ---------------------- | ----------------------- | --------------------- | -------- |
| `network_isolation_forest_v2` | `StandardScaler` | `network_scaler_v2.pkl` | `scaler.transform(feat_df)` | YES |
| `malware_xgboost_v2` | `StandardScaler` | `malware_scaler_v2.pkl` | NONE (`feat_df` passed directly to model) | **NO (P0)** |
| `phishing_url_v2` | `StandardScaler` | `phishing_url_scaler_v2.pkl` | NONE (`feat_df` passed directly to model) | **NO (P0)** |

---

## 5. Malware Pipeline

**Flow:**
`API` -> `InferenceEngine` -> `SOCAgent` -> `MalwareAgent` -> `LightGBM (predict_proba)` -> `Hardcoded Confidence (0.9)` -> `RiskEngine`

**Findings:**
1. The training script uses LightGBM, but saves the file as `malware_xgboost_v2.pkl`.
2. The runtime entirely omits the `StandardScaler` transformation. Raw features are pushed to the model resulting in garbage predictions.
3. The CNN image-based fallback is completely bypassed at runtime.

---

## 6. Network Pipeline

**Flow:**
`API` -> `InferenceEngine` -> `SOCAgent` -> `NetworkAgent` -> `StandardScaler` -> `IsolationForest (decision_function)` -> `Hardcoded Confidence (0.85)` -> `RiskEngine`

**Findings:**
1. Scaling is properly applied, but feature alignment is dangerous (blindly filters for `np.number` without confirming column count/order).
2. The LSTM model is trained but commented out in runtime (`# If history exists, we could run the LSTM here...`).

---

## 7. Phishing Pipeline

**Flow:**
`API` -> `InferenceEngine` -> `SOCAgent` -> `PhishingAgent` -> `extract_features (7 features)` -> `XGBoost (predict_proba)`

**Findings:**
1. `has_double_slash` is extracted during training but omitted during runtime extraction in `PhishingAgent`.
2. The `StandardScaler` is completely missing from runtime, meaning raw lengths and entropies are fed into a model trained on standard-scaled distributions.

---

## 8. Zero-Day Ensemble

**Architecture:**
```text
Training Script
       ↓
IsolationForest + Autoencoder
       ↓
Saved to artifacts
```

**Findings:**
The ensemble fusion is entirely **DISCONNECTED** from production.
- `SOCAgent.py` aggregates scores into a `scores_for_fusion` dict but explicitly leaves out `zeroday_score`.
- `RiskEngine` mathematically expects a `zeroday_score` with a `0.15` weight. Because it is absent, it defaults to 0.0, capping the maximum achievable threat risk across the entire platform to 0.85 (85%).

---

## 9. Confidence System

| Component | Confidence Source | Model-derived? | Hardcoded? |
| --------- | ----------------- | -------------- | ---------- |
| `PhishingAgent` | Hardcoded | NO | YES (`1.0`) |
| `MalwareAgent` | Hardcoded | NO | YES (`0.90`) |
| `NetworkAgent` | Hardcoded | NO | YES (`0.85`) |
| `ConfidenceAgent` | Rule-derived penalty | NO | NO (Heuristic) |

**Findings:**
Confidence is **NOT** model-derived. The pipeline calculates a naive probability from the models but immediately discards the model's confidence distribution. `ConfidenceAgent` assesses the "agreement" ratio (number of models flagging an anomaly / total active signals) rather than true probability calibration.

---

## 10. Risk System

**Findings:**
Risk is calculated in `RiskEngine` via a hardcoded weighted sum:
- Network: 0.35
- Malware: 0.25
- Phishing: 0.25
- Zeroday: 0.15

Because the `zeroday` score is dropped by `SOCAgent`, the system operates with a permanently crippled maximum threat score. True fusion does not exist; if phishing is confirmed at 1.0 (100%), the system only registers a 25% global risk increment.

---

## 11. Thresholds

| Model | Threshold | Purpose | Evidence | Configurable? |
| ----- | --------: | ------- | -------- | ------------- |
| `RiskEngine` | 0.81 | Critical Severity | YAML Config | YES (`severity_levels.critical`) |
| `NetworkAgent` | 0.85 | Block IP Firewall | Hardcoded in `act()` | NO |
| `MalwareAgent` | 0.85 | Terminate Process | Hardcoded in `act()` | NO |
| `PhishingAgent` | 0.90 | Quarantine | Hardcoded in `act()` | NO |

---

## 12. Detection Capability Matrix

| Detection | Implemented | Model/Rule | Runtime Connected | Tested |
| --- | --- | --- | --- | --- |
| Malware | YES | LightGBM | YES (broken scaler) | PARTIAL |
| Phishing | YES | XGBoost/LR | YES (broken scaler/feats) | PARTIAL |
| Network anomaly | YES | IsoForest | YES | PARTIAL |
| SQL Injection | NO | None | NO | NO |
| XSS | NO | None | NO | NO |
| Ransomware | NO | None | NO | NO |
| Brute Force | NO | None | NO | NO |
| Port Scan | NO | None | NO | NO |
| MITM | NO | None | NO | NO |
| IP Spoofing | NO | None | NO | NO |
| Credential Attack | NO | None | NO | NO |
| Insider Threat | NO | None | NO | NO |
| Zero Day | YES (Trained) | IF + AE | NO | NO |

---

## 13. Agent Capability Matrix

| Agent | Active? | Input | Output | Consumer | Real ML? | Rule-based? |
| --- | --- | --- | --- | --- | --- | --- |
| `NetworkAgent` | YES | NetFlow features | `threat_score`, `action` | `SOCAgent` | YES | YES |
| `MalwareAgent` | YES | PE features | `threat_score`, `action` | `SOCAgent` | YES | YES |
| `PhishingAgent` | YES | URL/Email | `url_threat`, `action` | `SOCAgent` | YES | YES |
| `SOCAgent` | YES | All telemetry | `unified_risk_score` | `InferenceEngine`| NO | YES |
| `ConfidenceAgent` | YES | Threat scores | `confidence_adjustment`| `InferenceEngine`| NO | YES |
| `CorrelationAgent` | YES | Threat scores | Correlation notes | `SOCAgent` | NO | YES |
| `OrchestrationAgent`| YES | Score, confidence| Final severity, action | `InferenceEngine`| NO | YES |

---

## 14. DistilBERT

**DistilBERT STATUS:** EXPERIMENTAL (LOADED BUT UNUSED)
**Recommendation:** DO NOT IMPLEMENT YET. It is loaded by `ModelLoader` if `transformers` is available, but the runtime `PhishingAgent` currently bypasses it completely in favor of TF-IDF + Logistic Regression. It adds extreme latency (150ms+ per inference) which defeats the "fast SOC" paradigm without proven ROI.

---

## 15. CNN/LSTM

**CNN/LSTM STATUS:** EXPERIMENTAL (TRAINED BUT DISCONNECTED)
**Recommendation:** DO NOT IMPLEMENT YET. `PhishingAgent` does not utilize the CNN (relies on XGBoost), and `NetworkAgent` does not invoke the LSTM. The features required for the LSTM (temporal window sequences) are not being accurately managed in real-time memory state.

---

## 16. Model Evaluation

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion Matrix | Validation Dataset |
| ----- | -------: | --------: | -----: | -: | ------: | ---------------- | ------------------ |
| `network_isolation_forest` | N/A | N/A | N/A | N/A | N/A | NOT AVAILABLE | Unsupervised |
| `malware_xgboost_v2` | Tracked | N/A | N/A | N/A | N/A | NOT AVAILABLE | 20% holdout split |
| `phishing_url_v2` | Tracked | N/A | N/A | N/A | N/A | NOT AVAILABLE | 20% holdout split |

Metrics generation is severely deficient.

---

## 17. Dataset Audit

| Model | Dataset | Samples | Classes | Split | Imbalance | Status |
| ----- | ------- | ------: | ------: | ----- | --------- | ------ |
| Network | `cicids_normal_only_1M` | 1,000,000 | 1 | None | N/A | ACTIVE |
| Malware | `ember_baseline_small` | ~694MB | 2 | 80/20 | UNKNOWN | ACTIVE |
| Phishing URL| `phishing_urls_cleaned`| ~9MB | 2 | 80/20 | UNKNOWN | ACTIVE |

---

## 18. Data Leakage

**DATA LEAKAGE RISK:** LOW
**Findings:** All training scripts correctly perform `train_test_split` prior to executing `scaler.fit_transform()` on the training set and `scaler.transform()` on the test set.

---

## 19. Runtime vs Training

| Model | Feature Match | Preprocessing Match | Class Match | Threshold Match | Overall |
| ----- | ------------- | ------------------- | ----------- | --------------- | ------- |
| Network | UNKNOWN (Relies on JSON payload mapping) | YES | YES | YES | PARTIAL |
| Malware | YES | NO (Scaler omitted) | YES | YES | **BROKEN** |
| Phishing | NO (Missing 1 feature) | NO (Scaler omitted) | YES | YES | **BROKEN** |

---

## 20. Performance Baseline

*Latency estimations based on synchronous CPU pipeline execution:*
- Network IsoForest: ~5-15ms
- Malware LightGBM: ~10-25ms
- Phishing XGBoost + TF-IDF: ~10-30ms
- XAI (SHAP fallback heuristics): ~2-5ms
Total synchronous penalty is well within realtime SOC tolerances, mostly due to omitting DL models.

---

## 21. Critical Findings

| Priority | Finding | File | Impact | Evidence |
| -------- | ------- | ---- | ------ | -------- |
| **P0** | Missing runtime scalers for Malware & Phishing | `malware_agent.py`, `phishing_agent.py` | Models receive completely alien distributions, resulting in garbage classifications and high false positives/negatives. | `predict_proba(feat_df)` without `scaler.transform`. |
| **P0** | Feature mismatch in Phishing URL | `phishing_agent.py` | Inference uses 7 features, but XGBoost was trained on 8 (`has_double_slash` missing). | `_extract_url_features` logic vs `train_phishing_url_v2.py`. |
| **P1** | Zero-Day Ensemble Disconnected | `soc_agent.py` | Drops the `zeroday_score`, capping the global risk score maximum at 85%. | `scores_for_fusion` dictionary omission. |
| **P1** | Hardcoded Confidence | `phishing_agent.py`, `network_agent.py` | Destroys model probability calibration, masking true uncertainty from analysts. | `confidence: 1.0` hardcoded dictionaries. |
| **P2** | Feature alignment risk in Network | `network_agent.py` | Blindly filters by `np.number`, risking misalignment if JSON payload adds numeric IDs. | `feat_df.select_dtypes(include=[np.number])`. |

---

## 22. Recommended Phase 3B

1. **Fix Missing Scalers (P0):** Inject `malware_scaler_v2` and `phishing_url_scaler_v2` into their respective agents during `observe()` or `decide()`.
2. **Fix Phishing Feature Mismatch (P0):** Add `has_double_slash` to `PhishingAgent._extract_url_features` to perfectly match the 8 features expected by XGBoost.
3. **Restore Zero-Day Ensemble (P1):** Ensure `zeroday_score` is parsed from the API and appended to `scores_for_fusion` in `SOCAgent`.
4. **Calibrate Confidence Scores (P1):** Remove hardcoded confidences (e.g., `1.0`, `0.85`) and replace them with mathematically derived margins from `predict_proba`.
5. **Enforce Network Feature Constraints (P2):** Hardcode the exact 78 expected columns in `NetworkAgent` rather than relying on `np.number` filtering.

---

PHASE 3A STATUS: AUDIT COMPLETE
SOURCE CODE CHANGES: 0
MODEL CHANGES: 0
DATABASE CHANGES: 0
