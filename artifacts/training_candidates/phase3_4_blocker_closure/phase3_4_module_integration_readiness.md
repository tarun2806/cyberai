# CyberAI — Phase 3.4 Cross-Module Integration Readiness Plan

Each module retains its **own independent feature contract, ingestion validation, and rollback target**, sharing only incident storage, evidence chains, and alert correlation.

| Module | Candidate | Verified Contract | Data / Ops Limitation | Required Pre-Integration Gate | Promotion Criteria | Rollback Target |
|---|---|---|---|---|---|---|
| **Phishing URL** | `core8_lightgbm` | `8` lexical features (exact match w/ `PhishingAgent`) | Blocked on scheme-less URLs (`FPR=55%`) | Scheme-present + scheme-less modern URL replay | FPR ≤ `1%`, Recall ≥ `85%` on fresh mixed URLs | `phishing_url_xgboost_v2.pkl` |
| **Email Spam Baseline** | `enron_spam_linear_svm` | Train-only TF-IDF (`5000`) + `9` structural | **Spam vs. ham (1999–2005), NOT phishing** | Acquire modern phishing email corpus | Evaluated on modern phishing email holdout | `phishing_email_logistic_v2.pkl` |
| **Malware PE** | `ember17_xgboost` (`thr=0.9028`) | `2,381`-dim EMBER v2 (PE-only) | `3.66%` FPR (~3,660 FPs / 100k benign) | Alert-only shadow replay on benign-heavy PE set | FPR ≤ `1%` signed benign; human-review only | `malware_lightgbm_2026_08.pkl` |
| **Network Anomaly** | `multiyear_xgboost` / `no_tcp_win_75` | `77`-feat CICIDS (`67/78` match vs. prod) | Silent zero-fill at `network_agent.py:57` | Fail-closed validator + live unit-parity replay | Zero silent fills; unseen-day recall verified | `network_isolation_forest_2026_08_12.pkl` |
