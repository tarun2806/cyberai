# Phase 7 — Feature Parity Audit

| Module | Production Feature Contract | Extractor | Parity Status | Key Gap / Skew |
|---|---|---|---|---|
| **Phishing URL** | `8` features (`phishing_url_scaler_v2.pkl`) | `PhishingAgent._extract_url_features()` & `InferenceEngine._extract_url_features_v2()` | **PARTIAL / SKEW** | `PhishingAgent` emits binary `0/1` flags; `InferenceEngine` emits **raw counts** (`url.count(...)`). `PhishingAgent.decide()` still has `.get(k, 0)`. |
| **Phishing Email** | `41`-word TF-IDF vocab (`phishing_email_tfidf_v2.pkl`) | `PhishingAgent.decide()` (`email_text.lower()`) | **BROKEN FOR REAL TRAFFIC** | Toy 41-token vocab; Phase 3 candidate uses 5,000-token Enron-Spam TF-IDF + 9 structural features (incompatible without retraining/promotion). |
| **Malware PE** | `2,381` EMBER features (`malware_scaler_2026_08.pkl`) | Pre-extracted `malware_features` dict validated by `validate_malware_features()` | **VERIFIED** | Strict fail-closed exact key/type/finiteness match (`n_features_in_=2381`). No raw PE binary feature extractor in backend. |
| **Network Anomaly** | `78` features (`cicids_prod_78_v1`, `network_scaler_2026_08_12.pkl`) | `validate_network_features()` | **VERIFIED (Prod) / BLOCKED (77-feat candidate)** | Prod 78-feat matches scaler 1:1. Phase 3.2 multi-year 77-feat candidate has `67` exact, `9` renamed, `1` added (`protocol`), `2` unavailable (`destination_port`, `fwd_header_length.1`). |
