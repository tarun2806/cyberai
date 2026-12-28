# Phase 7 — Model Inference Contracts Audit

## 1. Phishing URL (`PhishingAgent` vs. `InferenceEngine`)
- **Primary Model:** `phishing_url_xgboost_v2.pkl` (`XGBClassifier`, `n_features_in_=8`)
- **Scaler:** `phishing_url_scaler_v2.pkl` (`StandardScaler`, `feature_names_in_=['url_length', 'digit_count', 'special_count', 'has_at', 'has_dash', 'has_dot', 'has_double_slash', 'entropy']`)
- **Verified Defects:**
  1. **Training/Serving Feature Skew (HIGH):** `PhishingAgent._extract_url_features()` computes binary flags (`int('@' in url)`), whereas `InferenceEngine._extract_url_features_v2()` computes **raw counts** (`url.count('@')`, `url.count('-')`, `url.count('.')`, `url.count('//')`).
  2. **Silent Zero-Fill (MEDIUM):** `PhishingAgent.decide()` line 80 uses `features['url_features'].get(k, 0)` instead of rejecting missing feature keys.
  3. **Broken Secondary Fallback (HIGH):** `phishing_url_logistic_v2.pkl` is a `dict` (`['model', 'scaler', 'features']`), not a bare estimator; fallback call to `.predict_proba()` would raise `AttributeError`.
  4. **Scheme Shift (MEDIUM):** Phase 3 confirmed `PhiUSIIL` is 100% scheme-present while `urlset_2013` is 99.99% scheme-less.

## 2. Phishing Email (`PhishingAgent`)
- **Primary Model:** `phishing_email_logistic_v2.pkl` (`LogisticRegression`, `n_features_in_=41`)
- **Vectorizer:** `phishing_email_tfidf_v2.pkl` (`TfidfVectorizer`, **`vocabulary_` size = `41` words**)
- **Verified Defects:**
  1. **Toy 41-Word Vocabulary (HIGH):** Active email model only recognizes 41 hardcoded words (`amazon`, `birthday`, `ceo`, `lottery`, `password`, `wire`, etc.). Real-world emails map largely to all-zero vectors.
  2. **Spam vs. Phishing Conflation (MEDIUM):** Candidate `enron_spam_*` models classify generic spam vs. ham, not targeted phishing. Canonical evidence does not separate `spam_score` from `phishing_score`.
  3. **Missing Length/Contract Guard (LOW):** Unusually long email strings are lowercased and vectorized without explicit length bounds or `feature_contract_version`.

## 3. Malware PE (`MalwareAgent`)
- **Primary Model:** `malware_lightgbm_2026_08.pkl` (`LGBMClassifier`, `n_features_in_=2381`)
- **Scaler:** `malware_scaler_2026_08.pkl` (`StandardScaler`, `n_features_in_=2381`, `feature_names_in_` len `2381`)
- **Validation:** Strict fail-closed `validate_malware_features()` rejects empty dicts, missing/unexpected keys, `None`, `bool`, non-numeric, and non-finite values. **Zero silent imputation.**
- **Missing Model Behavior:** Returns `status: "DEGRADED"` with no `threat_score` (does **not** produce `CLEAN`).
- **Verified Defects:**
  1. **Policy Enforcement Gap (CRITICAL/HIGH):** `MalwareAgent.act()` proposes `"TERMINATE_PROCESS_AND_QUARANTINE_FILE"` for `threat > 0.85`. `PolicyEngine.evaluate_action()` only blocks `"BLOCK"` substring, `restricted_actions`, `CRITICAL` severity, and scores `> 90` — so scores **`86–90` (`HIGH`)** return **`APPROVED_BY_POLICY`**, violating the alert-only malware invariant.
  2. **Threshold:** Active production threshold is `0.5` (EMBER-2018 trained); Phase 3.3 alert-only `0.9028` applies to the EMBER-2017 benchmark candidate.

## 4. Network Anomaly (`NetworkAgent`)
- **Primary Model:** `network_isolation_forest_2026_08_12.pkl` (`IsolationForest`, `n_features_in_=78`)
- **Scaler:** `network_scaler_2026_08_12.pkl` (`StandardScaler`, `78` exact features matching `cicids_prod_78_v1`)
- **Zero-Day:** `zeroday_isolation_forest_v2.pkl` + `zeroday_scaler_v2.pkl` (`78` features, strictly validated)
- **Validation:** Strict fail-closed `validate_network_features()` eliminates silent zero-fill on `NetworkAgent.decide()` for both primary and zero-day paths.
- **Verified Defects:**
  1. **Model-Missing Numeric Fallback (HIGH):** When model/scaler is missing, `NetworkAgent.decide()` returns `"threat_score": 0.5, "zeroday_score": 0.5, "status": "FAIL_SUSPICIOUS"`. Any downstream consumer ignoring `status` sees a numeric `0.5`.
  2. **Legacy `_align_features()` Zero-Fill (MEDIUM):** `InferenceEngine._align_features()` lines 48–57 still zero-fills missing columns (`df[col] = 0`).
  3. **Unused Startup Artifact (LOW):** `zeroday_autoencoder.pkl` is loaded at startup but never called by `NetworkAgent.decide()`.
