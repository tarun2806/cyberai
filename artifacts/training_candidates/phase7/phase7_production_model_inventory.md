# Phase 7 — Production Model Inventory & Checksum Verification

- **Audit Date (UTC):** 2026-12-28
- **HEAD Commit:** `8239a438b17e5740bf7e4bb80376f320c38182da` (`main`)
- **Manifest:** `artifacts/artifacts_manifest.json` (`27` listed artifacts)
- **Integrity Result:** **`27/27 SHA-256 MATCH`** (zero tampered or missing manifest-listed files)
- **Production Artifacts Modified:** **None** (audit-only)

---

## 1. Active Production Primary Models & Scalers

| Module | Production Key (`models.yaml`) | File Path | Size (B) | SHA-256 (prefix) | Manifest | Framework / Class | Features |
|---|---|---|---|---|---|---|---|
| **Phishing URL** | `phishing_url_v2` | `artifacts/phishing/phishing_url_xgboost_v2.pkl` | `199,573` | `f555855fd426b120` | `MATCH` | `XGBClassifier` | `8` |
| **Phishing URL Scaler** | `phishing_url_scaler_v2` | `artifacts/scalers/phishing_url_scaler_v2.pkl` | `1,127` | `1df2b8038e828e6f` | `MATCH` | `StandardScaler` | `8` (`url_length`, `digit_count`, `special_count`, `has_at`, `has_dash`, `has_dot`, `has_double_slash`, `entropy`) |
| **Phishing Email** | `phishing_email_v2` | `artifacts/phishing/phishing_email_logistic_v2.pkl` | `1,183` | `60f764d4b4ca2089` | `MATCH` | `LogisticRegression` | **`41` (toy vocab!)** |
| **Phishing Email TF-IDF** | `phishing_email_tfidf_v2` | `artifacts/scalers/phishing_email_tfidf_v2.pkl` | `2,395` | `4f3255e28cc02d7c` | `MATCH` | `TfidfVectorizer` | **`41` words** |
| **Malware PE** | `malware_lightgbm_2026_08` | `artifacts/malware/malware_lightgbm_2026_08.pkl` | `488,532` | `f7d4c992b2c3a96a` | `MATCH` | `LGBMClassifier` | `2,381` (EMBER-2018) |
| **Malware PE Scaler** | `malware_scaler_2026_08` | `artifacts/scalers/malware_scaler_2026_08.pkl` | `75,903` | `f08f608474487ae1` | `MATCH` | `StandardScaler` | `2,381` |
| **Network Anomaly** | `network_isolation_forest_2026_08_12` | `artifacts/network/network_isolation_forest_2026_08_12.pkl` | `743,961` | `f90ca87f3d274d6b` | `MATCH` | `IsolationForest` | `78` (`cicids_prod_78_v1`) |
| **Network Scaler** | `network_scaler_2026_08_12` | `artifacts/scalers/network_scaler_2026_08_12.pkl` | `4,167` | `de730830f2b28f7a` | `MATCH` | `StandardScaler` | `78` |
| **Zero-Day IF** | `zeroday_isolation_forest_v2` | `artifacts/network/zeroday_isolation_forest_v2.pkl` | `850,617` | `da2c4930bc5da602` | `MATCH` | `IsolationForest` | `78` |
| **Zero-Day Scaler** | `zeroday_scaler_v2` | `artifacts/scalers/zeroday_scaler_v2.pkl` | `4,167` | `cc7877c640141f8b` | `MATCH` | `StandardScaler` | `78` |

---

## 2. Legacy / Rollback / Non-Primary Artifacts (Anomalies Flagged)

| File Path | Size (B) | SHA-256 (prefix) | Actual Object | Finding |
|---|---|---|---|---|
| `phishing/phishing_url_logistic_v2.pkl` | `1,990` | `45b40105f03e4029` | **`dict`** (`['model', 'scaler', 'features']`) | **BUG:** Configured as `secondary` fallback; calling `.predict_proba()` raises `AttributeError` |
| `phishing/phishing_email_baseline.pkl` | `40,875` | `facf9d1e78365263` | `LogisticRegression` (`5,000` feat) | Paired with `phishing_email_tfidf.pkl` (`5,000` vocab); NOT active |
| `malware/malware_xgboost_v2.pkl` | `118,124` | `17f966aba1ff5cb6` | **`LGBMClassifier`** (`2,381` feat) | Filename says `xgboost`, actual class is `LGBMClassifier`; single-class legacy invalid baseline |
| `malware/malware_ember_baseline.pkl` | `97,882,841` | `a2a915a36f1dc731` | `RandomForestClassifier` (`2,381` feat) | Legacy reference only |
| `network/network_isolation_forest_v2.pkl` | `893,209` | `226d4f56c31305a2` | `IsolationForest` (**`79` feat**) | Schema mismatch vs. active 78-feat contract; paired with `network_scaler_v2.pkl` (`79` feat) |
| `network/network_lightgbm_v2.pkl` | `1,065,316` | `f5d6a499f0754aee` | `LGBMClassifier` (`78` feat) | Legacy fallback |
| `network/network_xgboost_v2.pkl` | `802,214` | `ef9c22041650566b` | `XGBClassifier` (`78` feat) | Legacy secondary |
| `network/network_cicids_baseline.pkl` | `16,784,601` | `e10f911e5d1b13fc` | `RandomForestClassifier` (`78` feat) | Legacy baseline |
| `network/network_ctu13_baseline.pkl` | `75,221,289` | `95a015e9de17863c` | `RandomForestClassifier` (`7` feat) | Legacy CTU-13 baseline |
| `network/network_unsw_baseline.pkl` | `50,065,865` | `9d0ba99e76dc21e5` | `RandomForestClassifier` (`31` feat) | Legacy UNSW baseline |
| `network/zeroday_autoencoder.pkl` | `501,844` | `274ad0103f103daa` | `MLPRegressor` (`78` feat) | Loaded at startup; not invoked by `NetworkAgent.decide()` |

---

## 3. Production vs. Phase 3 / 3.2 Candidate Comparison

| Module | Production Model | Phase 3 / 3.2 Candidate (NOT Deployed) | Status |
|---|---|---|---|
| **Phishing URL** | `phishing_url_xgboost_v2.pkl` (8 feat) | `core8_lightgbm` (Val `82.10%`, Ext `58.06%`, AUC `0.790`), `fe24_xgboost` (Val `99.84%`, Ext `49.46%` due to `is_https`) | Strictly separated; candidate is benchmark-only |
| **Phishing Email** | `phishing_email_logistic_v2.pkl` (**41-word vocab**) | `enron_spam_tfidf_linear_svm_calibrated` (Test `98.65%`, F1 `0.986`, **spam/ham only**) | Strictly separated; candidate is NOT phishing-specific |
| **Malware PE** | `malware_lightgbm_2026_08.pkl` (EMBER-2018 100k, `F1=0.9449`, `AUC=0.9886`) | `malware_pe_ember17_xgboost` (2018 Test `87.72%`, `F1=0.883`, alert-only `thr=0.9028` FPR `3.66%`) | Strictly separated; prod already trained on EMBER-2018 |
| **Network** | `network_isolation_forest_2026_08_12.pkl` (78 feat, `cicids_prod_78_v1`) | `net_multiyear_77_xgboost` (2018 Holdout `94.68%`, `F1=0.865`, `AUC=0.973`, **77 feat**) | Strictly separated; 77↔78 schema mismatch blocks swap |
