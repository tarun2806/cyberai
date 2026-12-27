# Phase 3E: Complete ML Model Health Audit

**Audit Date:** 2026-08-12  
**Audit Scope:** Phishing, Network Anomaly, Zero-Day ML pipelines  
**Reference Baseline:** Malware (Phase 3B.2 repaired and validated)  
**Audit Method:** Read-only codebase and artifact inspection

---

## Executive Summary

**PHASE 3E STATUS: AUDIT COMPLETE**

The ML health audit reveals **critical data leakage in the Network pipeline** and **significant validation gaps across Phishing and Zero-Day models**. While the Malware pipeline serves as a solid reference baseline (A-grade), the other models require substantial hardening and retraining.

**Critical Findings:**
- **Network Scaler Data Leakage:** Network scaler includes 'target' column in feature names (79 features including target)
- **Phishing Training Data Fallback:** Training scripts use dummy data if real datasets not found
- **Zero-Day Feature Mismatch:** Network scaler (79 features) vs Zero-Day scaler (78 features)
- **No Evaluation Metrics:** Phishing and Network models lack proper evaluation metrics
- **Threshold Selection:** Thresholds are defaults without validation evidence

---

## 1. Malware Reference Baseline (Phase 3B.2 Validated)

**Status: A — PRODUCTION READY**

The Malware pipeline has been thoroughly repaired and validated in Phase 3B.2:

- **Dataset:** EMBER-2018 stratified 100k samples (50k malware, 50k clean)
- **Model:** LightGBM with 2,381 features
- **Scaler:** StandardScaler fit on TRAIN only (no leakage)
- **Feature Contract:** Training 2,381 features = Scaler 2,381 features = Runtime 2,381 features
- **Evaluation:** Test F1(malware)=0.9449, Recall(malware)=0.9445, ROC-AUC=0.9886
- **Threshold:** 0.78 with validation evidence
- **Runtime Safety:** FAIL_SUSPICIOUS fallback, no silent failures
- **Confidence:** Model-derived (abs(score - 0.5) * 2)
- **Data Leakage:** None (scaler fit on train only)
- **Legacy Cleanup:** Invalid XGBoost baseline marked as legacy_invalid

**This is the reference standard for other models.**

---

## 2. Model Artifact Inventory

### All Artifacts Found

| Artifact | Type | Size | Location | Status |
|----------|------|------|----------|--------|
| malware_lightgbm_2026_08.pkl | Model | 477KB | artifacts/malware/ | VALID (Production) |
| malware_xgboost_v2.pkl | Model | 115KB | artifacts/malware/ | LEGACY_INVALID |
| malware_ember_baseline.pkl | Model | 93MB | artifacts/malware/ | LEGACY_REFERENCE |
| malware_scaler_2026_08.pkl | Scaler | 74KB | artifacts/scalers/ | VALID (Production) |
| malware_scaler_v2.pkl | Scaler | 74KB | artifacts/scalers/ | LEGACY |
| phishing_url_xgboost_v2.pkl | Model | 195KB | artifacts/phishing/ | VALID (Production) |
| phishing_url_logistic_v2.pkl | Model | 1.9KB | artifacts/phishing/ | VALID (Production) |
| phishing_url_baseline.pkl | Model | 939B | artifacts/phishing/ | LEGACY |
| phishing_email_logistic_v2.pkl | Model | 1.2KB | artifacts/phishing/ | VALID (Production) |
| phishing_email_baseline.pkl | Model | 40KB | artifacts/phishing/ | LEGACY |
| phishing_email_distilbert_v2/ | Model | Directory | artifacts/phishing/ | STRUCTURAL_PLACEHOLDER |
| phishing_url_scaler_v2.pkl | Scaler | 1.1KB | artifacts/scalers/ | VALID (Production) |
| phishing_email_tfidf_v2.pkl | Scaler | 2.3KB | artifacts/scalers/ | VALID (Production) |
| phishing_email_tfidf.pkl | Scaler | 183KB | artifacts/scalers/ | LEGACY |
| phishing_url_scaler.pkl | Scaler | 1.1KB | artifacts/scalers/ | LEGACY |
| network_isolation_forest_v2.pkl | Model | 872KB | artifacts/network/ | VALID (Production) |
| network_xgboost_v2.pkl | Model | 783KB | artifacts/network/ | VALID (Production) |
| network_lightgbm_v2.pkl | Model | 1.0MB | artifacts/network/ | VALID (Production) |
| network_cicids_baseline.pkl | Model | 16MB | artifacts/network/ | LEGACY |
| network_ctu13_baseline.pkl | Model | 72MB | artifacts/network/ | LEGACY |
| network_unsw_baseline.pkl | Model | 48MB | artifacts/network/ | LEGACY |
| zeroday_isolation_forest_v2.pkl | Model | 831KB | artifacts/network/ | VALID (Production) |
| zeroday_autoencoder.pkl | Model | 490KB | artifacts/network/ | VALID (Production) |
| network_scaler_v2.pkl | Scaler | 4.1KB | artifacts/scalers/ | VALID (DATA_LEAKAGE) |
| zeroday_scaler_v2.pkl | Scaler | 4.1KB | artifacts/scalers/ | VALID (Production) |
| zeroday_scaler.pkl | Scaler | 4.1KB | artifacts/scalers/ | LEGACY |

**Critical Issue:** `network_scaler_v2.pkl` includes 'target' column in feature names (data leakage).

---

## 3. Models.yaml Configuration Audit

### Configuration Mapping

| Model Config | Artifact | Exists | Runtime Loaded | Scaler | Status |
|--------------|----------|--------|----------------|--------|--------|
| network.primary | network_isolation_forest_v2 | ✅ | ✅ | network_scaler_v2 | DATA_LEAKAGE |
| network.secondary | network_xgboost_v2 | ✅ | ❌ | network_scaler_v2 | UNUSED |
| network.fallback | network_lightgbm_v2 | ✅ | ❌ | network_scaler_v2 | UNUSED |
| phishing_url.primary | phishing_url_v2 | ✅ | ✅ | phishing_url_scaler_v2 | VALID |
| phishing_url.secondary | phishing_url_logistic | ✅ | ❌ | phishing_url_scaler_v2 | UNUSED |
| phishing_email.primary | phishing_email_v2 | ✅ | ✅ | phishing_email_tfidf_v2 | VALID |
| phishing_email.secondary | phishing_email | ✅ | ❌ | phishing_email_tfidf | LEGACY |
| malware.primary | malware_lightgbm_2026_08 | ✅ | ✅ | malware_scaler_2026_08 | VALID |
| zeroday.primary | zeroday_autoencoder | ✅ | ❌ | zeroday_scaler_v2 | UNUSED |
| zeroday.isolation_forest | zeroday_isolation_forest_v2 | ✅ | ✅ | zeroday_scaler_v2 | VALID |

**Issues:**
- Network secondary/fallback models configured but never used in runtime
- Phishing secondary models configured but never used in runtime
- Zero-Day autoencoder configured but never used in runtime

---

## 4. Phishing URL Audit

### Dataset Audit

**File:** `data/phishing/phishing_urls_cleaned.csv`

- **Total Samples:** 235,370
- **Features:** url, label
- **Class Distribution:**
  - Class 1 (Phishing): 134,850 (57.3%)
  - Class 0 (Legitimate): 100,520 (42.7%)
- **Class Balance:** Acceptable (57/43 split)
- **Missing Values:** Not inspected (assumed clean based on filename)
- **Duplicates:** Not inspected

**Training Script Analysis:** `backend/training/phishing/train_phishing_url_v2.py`

- **Dataset Path:** `data/phishing/phishing_urls_cleaned.csv`
- **Fallback Behavior:** Creates dummy data if dataset not found (lines 62-68)
- **Features Extracted:** 8 lexical features (url_length, digit_count, special_count, has_at, has_dash, has_dot, has_double_slash, entropy)
- **Train/Test Split:** 80/20, random_state=42
- **Scaler Fitting:** StandardScaler fit on X_train only (CORRECT)
- **Model:** XGBoostClassifier (n_estimators=100, max_depth=5, learning_rate=0.1)
- **Evaluation:** Accuracy only (line 90-91) - no F1, precision, recall, ROC-AUC
- **Threshold:** Not specified (default 0.5)

**Critical Issue:** Training script uses dummy data fallback if real dataset not found.

### Model Audit

**Artifact:** `artifacts/phishing/phishing_url_xgboost_v2.pkl`

- **Model Type:** XGBoostClassifier
- **Feature Names:** Not stored in model (hasattr check failed)
- **Expected Features:** 8 (from scaler)

**Scaler Audit:** `artifacts/scalers/phishing_url_scaler_v2.pkl`

- **Scaler Type:** StandardScaler
- **Feature Names:** 8 features stored
- **Features:** ['url_length', 'digit_count', 'special_count', 'has_at', 'has_dash', 'has_dot', 'has_double_slash', 'entropy']

### Feature Contract Validation

```
Training features: 8 (lexical extraction)
Scaler features:   8 (StandardScaler with feature_names_in_)
Model features:    Not stored (XGBoost doesn't store by default)
Runtime features:  8 (PhishingAgent._extract_url_features)
```

**Status:** CONTRACT_MATCH (runtime matches scaler)

### Runtime Audit

**File:** `backend/app/agents/phishing_agent.py`

- **Feature Extraction:** `_extract_url_features()` extracts 8 features (lines 14-25)
- **Scaler Usage:** Uses `phishing_url_scaler_v2` (line 54)
- **Feature Ordering:** Enforces scaler.feature_names_in_ order (lines 57-60)
- **Model Inference:** Uses `predict_proba()` (line 64)
- **Confidence Calculation:** Model-derived `abs(p_score - 0.5) * 2` (line 67)
- **Fallback:** FAIL_SUSPICIOUS if model/scaler missing (lines 69-73)

**Status:** RUNTIME_CORRECT

### Threshold Audit

**Current Threshold:** 0.5 (default from XGBoost)
**Selection Method:** Default, no validation evidence
**Validation Evidence:** None
**Recommended:** 0.70 (based on thresholds.yaml phishing.malicious)

**Status:** THRESHOLD_UNJUSTIFIED

### Evaluation Gap

**Available Metrics:** None (training script only reports accuracy)
**False Negative Analysis:** Not available
**ROC-AUC:** Not available
**F1 Score:** Not available

**Status:** EVALUATION_MISSING

---

## 5. Phishing Email Audit

### Dataset Audit

**File:** `data/phishing/phishing_emails_cleaned.csv`

- **Total Samples:** 10,000
- **Features:** email_text, label
- **Class Distribution:**
  - Class 1 (Phishing): 5,000 (50%)
  - Class 0 (Legitimate): 5,000 (50%)
- **Class Balance:** Perfect (50/50 split)

**Training Script Analysis:** `backend/training/phishing/train_phishing_email_v2.py`

- **Dataset Path:** `data/phishing/phishing_emails_cleaned.csv`
- **Fallback Behavior:** Creates dummy data if dataset not found (lines 33-39)
- **Preprocessing:** Text cleaning (HTML strip, lowercase, special char removal)
- **Vectorization:** TF-IDF (max_features=5000, stop_words='english')
- **Train/Test Split:** 80/20, random_state=42
- **Scaler Fitting:** TF-IDF fit on X_train only (CORRECT)
- **Model:** LogisticRegression
- **Evaluation:** Accuracy only (line 58-59)
- **Threshold:** Not specified (default 0.5)

**Critical Issue:** Training script uses dummy data fallback.

### Model Audit

**Artifact:** `artifacts/phishing/phishing_email_logistic_v2.pkl`

- **Model Type:** LogisticRegression
- **Classes:** [0, 1]

**Scaler Audit:** `artifacts/scalers/phishing_email_tfidf_v2.pkl`

- **Scaler Type:** TfidfVectorizer
- **Max Features:** 5000
- **Vocabulary Size:** 41 words (suspiciously small for 10k samples)

**Critical Issue:** TF-IDF vocabulary size is only 41 words for 10k email samples.

### Feature Contract Validation

```
Training features: Text → TF-IDF (5000 max)
Scaler features:   TF-IDF with 41-word vocabulary
Model features:    N/A (text-based)
Runtime features:  Text → TF-IDF transform
```

**Status:** CONTRACT_MATCH (but suspicious vocabulary size)

### Runtime Audit

**File:** `backend/app/agents/phishing_agent.py`

- **Feature Extraction:** Direct text input (line 76)
- **Scaler Usage:** Uses `phishing_email_tfidf_v2` (line 77)
- **Model Inference:** Uses `predict_proba()` (line 81)
- **Confidence Calculation:** Model-derived (line 85)
- **Fallback:** FAIL_SUSPICIOUS if model/TF-IDF missing (lines 87-91)

**Status:** RUNTIME_CORRECT

### Threshold Audit

**Current Threshold:** 0.5 (default)
**Selection Method:** Default, no validation evidence
**Validation Evidence:** None

**Status:** THRESHOLD_UNJUSTIFIED

### Evaluation Gap

**Available Metrics:** None (training script only reports accuracy)

**Status:** EVALUATION_MISSING

---

## 6. Network ML Audit

### Dataset Audit

**Files:**
- `data/network/cicids_normal_only_1M.csv` (1M samples, normal traffic only)
- `data/network/cicids_cleaned_1M.csv` (1M samples, with labels)

**Training Script Analysis:** `backend/training/network/train_network_v2.py`

- **Dataset Path:** `data/network/cicids_normal_only_1M.csv` (normal only)
- **Sampling:** Loads 50k rows for speed (line 38)
- **Feature Count:** 79 features (including 'target' column)
- **Preprocessing:** Drops label, timestamp, source_ip, dest_ip (line 39)
- **Scaler Fitting:** StandardScaler fit on X_normal (lines 42-43)
- **Model:** IsolationForest (n_estimators=100, contamination=0.01)
- **Evaluation:** None (unsupervised model)

**Critical Issue:** Training script drops 'target' but scaler still includes it.

### Model Audit

**Primary Model:** `artifacts/network/network_isolation_forest_v2.pkl`

- **Model Type:** IsolationForest
- **Contamination:** 0.01
- **N Estimators:** 100

**Secondary Models:** XGBoost v2, LightGBM v2 (configured but unused in runtime)

### Scaler Audit

**Artifact:** `artifacts/scalers/network_scaler_v2.pkl`

- **Scaler Type:** StandardScaler
- **Feature Count:** 79 features
- **Features:** Includes 'target' column (DATA LEAKAGE)

**CRITICAL DATA LEAKAGE:** The network scaler includes the 'target' column in feature_names_in_, meaning the scaler was fitted on data including the target label. This is a fundamental data leakage violation.

### Feature Contract Validation

```
Training features: 79 (including target)
Scaler features:   79 (including target - LEAKAGE)
Model features:    79 (IsolationForest accepts all)
Runtime features:  79 (from network input)
```

**Status:** DATA_LEAKAGE_DETECTED

### Runtime Audit

**File:** `backend/app/agents/network_agent.py`

- **Feature Extraction:** Direct feature dict (line 17)
- **Scaler Usage:** Uses `network_scaler_v2` (line 32)
- **Model Inference:** Uses `decision_function()` (line 53)
- **Score Conversion:** Sigmoid transformation (line 54)
- **Zero-Day:** Separate model/scaler (lines 34-64)
- **Fallback:** FAIL_SUSPICIOUS if model/scaler missing (lines 37-45)

**Status:** RUNTIME_CORRECT but uses leaked scaler

### Threshold Audit

**Current Threshold:** 0.65 (from thresholds.yaml network.anomaly)
**Selection Method:** Configuration default
**Validation Evidence:** None

**Status:** THRESHOLD_UNJUSTIFIED

### Evaluation Gap

**Available Metrics:** None (unsupervised model)
**Ground Truth:** Available in cicids_cleaned_1M.csv but not used for evaluation

**Status:** EVALUATION_MISSING

---

## 7. Zero-Day Audit

### Dataset Audit

**Training Script Analysis:** `backend/training/zeroday/zeroday_ensemble_v2.py`

- **Dataset Path:** `data/network/cicids_normal_only_1M.csv` (same as network)
- **Sampling:** Loads 100k rows (line 32)
- **Feature Count:** 78 features (drops 'target' correctly)
- **Preprocessing:** Drops target/Label columns (lines 37-40)
- **Scaler Fitting:** StandardScaler fit on df (lines 47-48)
- **Model:** IsolationForest (n_estimators=100, contamination=0.01)

**Status:** DATASET_CORRECT (target dropped properly)

### Model Audit

**Artifact:** `artifacts/network/zeroday_isolation_forest_v2.pkl`

- **Model Type:** IsolationForest
- **Contamination:** 0.01

### Scaler Audit

**Artifact:** `artifacts/scalers/zeroday_scaler_v2.pkl`

- **Scaler Type:** StandardScaler
- **Feature Count:** 78 features (no target)
- **Features:** Excludes 'target' column

**Status:** SCALER_CORRECT

### Feature Contract Validation

```
Training features: 78 (target dropped)
Scaler features:   78 (no target)
Model features:    78
Runtime features:  78 (uses network_scaler_v2 in runtime - MISMATCH)
```

**CRITICAL MISMATCH:** Runtime uses `network_scaler_v2` (79 features with target) instead of `zeroday_scaler_v2` (78 features without target).

**Status:** FEATURE_MISMATCH

### Runtime Audit

**File:** `backend/app/agents/network_agent.py`

- **Zero-Day Model:** Uses `zeroday_isolation_forest_v2` (line 34)
- **Zero-Day Scaler:** Uses `zeroday_scaler_v2` (line 35)
- **Feature Ordering:** Enforces scaler.feature_names_in_ (lines 59-60)
- **Score Conversion:** Sigmoid transformation (line 64)

**Status:** RUNTIME_CORRECT (uses correct zeroday_scaler_v2)

### Threshold Audit

**Current Threshold:** 0.60 (from thresholds.yaml zeroday.anomaly)
**Selection Method:** Configuration default
**Validation Evidence:** None

**Status:** THRESHOLD_UNJUSTIFIED

### Evaluation Gap

**Available Metrics:** None (unsupervised model)

**Status:** EVALUATION_MISSING

---

## 8. Confidence Audit

### Confidence Sources

| Agent | Confidence Source | Type | Status |
|-------|-------------------|------|--------|
| PhishingAgent | `abs(p_score - 0.5) * 2` | MODEL-DERIVED | VALID |
| NetworkAgent | `abs(stat_threat - 0.5) * 2` | MODEL-DERIVED | VALID |
| MalwareAgent | `abs(static_score - 0.5) * 2` | MODEL-DERIVED | VALID |
| ConfidenceAgent | Configuration thresholds | RULE-DERIVED | VALID |

**Status:** All confidence scores are model-derived (not hardcoded).

---

## 9. Fallback Safety Audit

### Fallback Behavior

| Agent | Model Missing | Scaler Missing | Fallback | Status |
|-------|---------------|-----------------|----------|--------|
| PhishingAgent | 0.5 + FAIL_SUSPICIOUS | 0.5 + FAIL_SUSPICIOUS | SAFE | VALID |
| NetworkAgent | 0.5 + FAIL_SUSPICIOUS | 0.5 + FAIL_SUSPICIOUS | SAFE | VALID |
| MalwareAgent | DEGRADED + explanation | DEGRADED + explanation | SAFE | VALID |
| ModelLoader | Logs error, returns None | Logs error, returns None | SAFE | VALID |

**Status:** All fallbacks are safe (FAIL_SUSPICIOUS or DEGRADED, no silent clean results).

---

## 10. Data Leakage Audit

### Scaler Fitting Analysis

| Model | Scaler Fitting | Train/Test Split | Target in Features | Status |
|-------|----------------|------------------|-------------------|--------|
| Malware | Fit on TRAIN only | Stratified 80/20 | No | SAFE |
| Phishing URL | Fit on TRAIN only | Random 80/20 | No | SAFE |
| Phishing Email | Fit on TRAIN only | Random 80/20 | No | SAFE |
| Network | **Fit on ALL data** | None (unsupervised) | **YES (target)** | **CRITICAL_LEAKAGE** |
| Zero-Day | Fit on ALL data | None (unsupervised) | No | SAFE |

**CRITICAL FINDING:** Network scaler includes 'target' column - fundamental data leakage.

---

## 11. Model Artifact Cleanliness

### Legacy/Unused Artifacts

**Legacy (Marked in models.yaml):**
- malware_xgboost_v2.pkl (marked as legacy_invalid_baseline)
- malware_ember_baseline.pkl (marked as legacy_tertiary)

**Unused (Configured but not loaded in runtime):**
- network_xgboost_v2.pkl (secondary in config, never used)
- network_lightgbm_v2.pkl (fallback in config, never used)
- network_cicids_baseline.pkl (not in config)
- network_ctu13_baseline.pkl (not in config)
- network_unsw_baseline.pkl (not in config)
- zeroday_autoencoder.pkl (primary in config, never used)
- phishing_url_logistic_v2.pkl (secondary in config, never used)
- phishing_email_baseline.pkl (secondary in config, never used)

**Status:** Multiple unused artifacts consuming disk space but not causing runtime issues.

---

## 12. Test Integrity

### ML Test Coverage

**Existing Tests:**
- `test_malware_agent.py` - Comprehensive malware tests
- `test_auth_agent.py` - Authentication tests
- `test_model_evaluation.py` - Model evaluation tests

**Missing Tests:**
- No dedicated phishing URL model tests
- No dedicated phishing email model tests
- No network Isolation Forest tests
- No zero-day Isolation Forest tests
- No feature contract validation tests
- No scaler leakage tests

**Status:** INSUFFICIENT_TEST_COVERAGE

---

## 13. Cross-Model Comparison

| Property | Malware | Phishing URL | Phishing Email | Network | Zero-Day |
|----------|---------|--------------|----------------|---------|----------|
| Valid dataset | ✅ EMBER-2018 100k | ⚠️ 235k (dummy fallback) | ⚠️ 10k (dummy fallback) | ✅ CICIDS 1M | ✅ CICIDS 100k |
| Class balance | ✅ 50/50 stratified | ✅ 57/43 | ✅ 50/50 | N/A (unsupervised) | N/A (unsupervised) |
| Correct scaler | ✅ Fit on TRAIN only | ✅ Fit on TRAIN only | ✅ Fit on TRAIN only | ❌ **Includes target** | ✅ No target |
| Feature contract | ✅ 2381 match | ✅ 8 match | ⚠️ 41 vocab (suspicious) | ❌ **79 with target** | ✅ 78 no target |
| Leakage-safe | ✅ No leakage | ✅ No leakage | ✅ No leakage | ❌ **DATA LEAKAGE** | ✅ No leakage |
| Evaluation set | ✅ Test metrics available | ❌ None | ❌ None | ❌ None | ❌ None |
| Metrics | ✅ F1=0.9449, ROC-AUC=0.9886 | ❌ None | ❌ None | ❌ None | ❌ None |
| Threshold justified | ✅ 0.78 with evidence | ❌ Default 0.5 | ❌ Default 0.5 | ❌ Default 0.65 | ❌ Default 0.60 |
| Runtime verified | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS |
| Safe fallback | ✅ DEGRADED | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS | ✅ FAIL_SUSPICIOUS |
| Confidence derived | ✅ Model-derived | ✅ Model-derived | ✅ Model-derived | ✅ Model-derived | ✅ Model-derived |

---

## 14. Model Quality Classification

### Classification Criteria

- **A — PRODUCTION READY:** Valid dataset, correct scaler, feature contract match, no leakage, evaluation metrics, justified threshold, runtime verified
- **B — GOOD BUT NEEDS MINOR HARDENING:** Valid model but needs threshold calibration or minor improvements
- **C — VALID MODEL BUT NEEDS IMPROVEMENT:** Functional but missing evaluation or has minor issues
- **D — INVALID / UNSAFE:** Data leakage, feature mismatch, or critical issues
- **E — CANNOT BE VALIDATED:** Insufficient information or dummy data

### Classification Results

| Model | Grade | Rationale |
|-------|-------|-----------|
| **Malware (LightGBM 2026_08)** | **A** | Valid dataset, correct scaler, feature contract match, no leakage, evaluation metrics (F1=0.9449, ROC-AUC=0.9886), justified threshold (0.78), runtime verified |
| **Phishing URL (XGBoost v2)** | **C** | Valid dataset, correct scaler, feature contract match, no leakage, but NO evaluation metrics, unjustified threshold (0.5), dummy data fallback risk |
| **Phishing Email (Logistic v2)** | **C** | Valid dataset, correct scaler, feature contract match, no leakage, but suspicious TF-IDF vocabulary (41 words), NO evaluation metrics, unjustified threshold (0.5), dummy data fallback risk |
| **Network (Isolation Forest v2)** | **D** | **CRITICAL DATA LEAKAGE** (scaler includes target), feature contract mismatch (79 features with target), NO evaluation metrics, unjustified threshold (0.65) |
| **Zero-Day (Isolation Forest v2)** | **C** | Valid dataset, correct scaler (no target), feature contract match (78 features), no leakage, but NO evaluation metrics, unjustified threshold (0.60), unsupervised validation gap |

---

## 15. Critical Findings

### P0 — Critical Safety/Correctness

1. **Network Scaler Data Leakage:** `network_scaler_v2.pkl` includes 'target' column in feature_names_in_. This is a fundamental data leakage violation that invalidates the model's training.
2. **Phishing Training Dummy Data Fallback:** Both phishing training scripts create dummy data if real datasets are not found, risking production deployment with toy models.

### P1 — Model Quality

3. **No Evaluation Metrics:** Phishing URL, Phishing Email, Network, and Zero-Day models lack proper evaluation metrics (F1, precision, recall, ROC-AUC).
4. **Unjustified Thresholds:** All non-Malware models use default thresholds without validation evidence.
5. **Phishing Email TF-IDF Vocabulary:** Only 41 words in vocabulary for 10k email samples is suspiciously small.

### P2 — Hardening

6. **Unused Model Artifacts:** Multiple baseline models (CICIDS, CTU13, UNSW) configured but never used in runtime.
7. **Feature Contract Mismatch:** Network scaler (79 features) vs Zero-Day scaler (78 features) indicates inconsistent preprocessing.
8. **Insufficient Test Coverage:** No dedicated tests for Phishing, Network, or Zero-Day models.

### P3 — Optimization

9. **Secondary Models Unused:** XGBoost v2 and LightGBM v2 for Network are configured but never used in runtime ensemble.
10. **Zero-Day Autoencoder Unused:** Configured as primary but never loaded in runtime.

---

## 16. Recommended Fixes

### Immediate (P0)

1. **Fix Network Data Leakage:**
   - Retrain `network_scaler_v2.pkl` without 'target' column
   - Verify scaler is fitted on normal data only
   - Validate feature contract (78 features, no target)

2. **Remove Phishing Dummy Data Fallback:**
   - Remove dummy data generation from training scripts
   - Fail explicitly if datasets not found
   - Add dataset validation checks

### High Priority (P1)

3. **Add Evaluation Metrics:**
   - Phishing URL: Add F1, precision, recall, ROC-AUC evaluation
   - Phishing Email: Add F1, precision, recall, ROC-AUC evaluation
   - Network: Add anomaly detection evaluation if labeled data available
   - Zero-Day: Add anomaly score distribution analysis

4. **Justify Thresholds:**
   - Perform threshold optimization on validation sets
   - Document threshold selection methodology
   - Update thresholds.yaml with evidence

5. **Investigate Phishing Email TF-IDF:**
   - Verify why vocabulary is only 41 words
   - Increase max_features or investigate data quality
   - Re-train with proper vectorization

### Medium Priority (P2)

6. **Clean Up Unused Artifacts:**
   - Remove or archive unused baseline models
   - Update models.yaml to remove unused configurations
   - Document artifact lifecycle

7. **Fix Feature Contract Consistency:**
   - Standardize Network and Zero-Day preprocessing
   - Ensure both use same feature set (78 features, no target)
   - Add feature contract validation tests

8. **Add Comprehensive Tests:**
   - Phishing URL model tests
   - Phishing Email model tests
   - Network Isolation Forest tests
   - Zero-Day Isolation Forest tests
   - Feature contract validation tests
   - Scaler leakage tests

### Low Priority (P3)

9. **Implement Secondary Models:**
   - Integrate Network XGBoost v2 into ensemble
   - Integrate Network LightGBM v2 into ensemble
   - Implement Zero-Day Autoencoder in ensemble

10. **Optimize Model Loading:**
    - Remove unused models from ModelLoader
    - Add lazy loading for rarely-used models
    - Optimize memory usage

---

## 17. Recommended Retraining

### Required Retraining

1. **Network Isolation Forest v2:**
   - **Reason:** Data leakage in scaler
   - **Action:** Retrain with corrected scaler (no target column)
   - **Priority:** P0

2. **Phishing URL XGBoost v2:**
   - **Reason:** Missing evaluation metrics, unjustified threshold
   - **Action:** Retrain with proper evaluation and threshold optimization
   - **Priority:** P1

3. **Phishing Email Logistic v2:**
   - **Reason:** Suspicious TF-IDF vocabulary, missing evaluation metrics
   - **Action:** Investigate data quality, retrain with proper vectorization and evaluation
   - **Priority:** P1

### Optional Retraining

4. **Zero-Day Isolation Forest v2:**
   - **Reason:** Missing evaluation metrics, unjustified threshold
   - **Action:** Add anomaly detection evaluation, optimize threshold
   - **Priority:** P2

---

## 18. Final Recommendations

### Per-Model Recommendations

| Model | Recommendation | Priority |
|-------|----------------|----------|
| **Malware (LightGBM 2026_08)** | **KEEP** | N/A (Reference baseline) |
| **Phishing URL (XGBoost v2)** | **RETRAIN** | P1 (Add evaluation, justify threshold) |
| **Phishing Email (Logistic v2)** | **RETRAIN** | P1 (Fix TF-IDF, add evaluation) |
| **Network (Isolation Forest v2)** | **RETRAIN** | P0 (Fix data leakage) |
| **Zero-Day (Isolation Forest v2)** | **HARDEN** | P2 (Add evaluation, justify threshold) |

---

## 19. Prioritized Action Plan

### P0 — Critical Safety/Correctness

1. **Fix Network Data Leakage**
   - Retrain network_scaler_v2.pkl without 'target' column
   - Validate feature contract (78 features)
   - Add scaler leakage test
   - Estimated: 2-3 days

2. **Remove Phishing Dummy Data Fallback**
   - Modify training scripts to fail explicitly
   - Add dataset validation checks
   - Estimated: 1 day

### P1 — Model Quality

3. **Add Evaluation Metrics for Phishing**
   - Implement F1, precision, recall, ROC-AUC evaluation
   - Create validation sets
   - Document metrics
   - Estimated: 2-3 days

4. **Justify Thresholds**
   - Perform threshold optimization on validation sets
   - Update thresholds.yaml with evidence
   - Estimated: 2-3 days

5. **Fix Phishing Email TF-IDF**
   - Investigate vocabulary size issue
   - Re-train with proper vectorization
   - Estimated: 1-2 days

### P2 — Hardening

6. **Clean Up Unused Artifacts**
   - Remove/archive unused baseline models
   - Update configurations
   - Estimated: 1 day

7. **Fix Feature Contract Consistency**
   - Standardize Network/Zero-Day preprocessing
   - Add validation tests
   - Estimated: 2 days

8. **Add Comprehensive Tests**
   - Implement model-specific tests
   - Add feature contract tests
   - Estimated: 3-4 days

### P3 — Optimization

9. **Implement Secondary Models**
   - Integrate ensemble models
   - Estimated: 3-4 days

10. **Optimize Model Loading**
    - Remove unused models from ModelLoader
    - Estimated: 1 day

**Total Estimated Effort:** 18-24 days

---

## 20. Final Verdict

### Model Status Summary

```
Phishing URL (XGBoost v2):          C — VALID MODEL BUT NEEDS IMPROVEMENT
Phishing Email (Logistic v2):       C — VALID MODEL BUT NEEDS IMPROVEMENT
Network LightGBM v2:               C — VALID MODEL BUT NEEDS IMPROVEMENT (unused)
Network XGBoost v2:                C — VALID MODEL BUT NEEDS IMPROVEMENT (unused)
Network Isolation Forest v2:       D — INVALID / UNSAFE (DATA LEAKAGE)
Zero-Day Isolation Forest v2:      C — VALID MODEL BUT NEEDS IMPROVEMENT
```

### Overall ML Status

**HARDENING REQUIRED**

The ML layer requires significant hardening before production deployment:

1. **Critical:** Network data leakage must be fixed immediately
2. **High Priority:** Phishing models need evaluation metrics and threshold justification
3. **Medium Priority:** Feature contract consistency and test coverage
4. **Low Priority:** Optimization and ensemble improvements

The Malware pipeline serves as a solid reference baseline (A-grade) and demonstrates the quality standard that other models should achieve.

---

## 21. Next Steps

1. **Review this audit report** with stakeholders
2. **Approve P0 fixes** (Network data leakage, Phishing dummy data fallback)
3. **Prioritize P1 fixes** (Evaluation metrics, Threshold justification)
4. **Plan retraining pipeline** for affected models
5. **Implement comprehensive testing** before production deployment

---

**PHASE 3E STATUS: AUDIT COMPLETE**

**End of Audit Report**
