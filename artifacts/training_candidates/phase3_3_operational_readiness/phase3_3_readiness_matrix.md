# CyberAI — Phase 3.3 Cross-Module Operational Readiness Matrix

| Module | Candidate | Generalization | FPR Suitability | Schema Readiness | Operational Status |
|---|---|---|---|---|---|
| **Phishing URL** | `core8_lightgbm` | Good ranking (`AUC=0.7914`) | Blocked on scheme-less (`0.55–0.78`); ok on scheme-present | **Ready** (exact 8-feat match) | **Shadow-eval eligible (scheme-present only)** |
| **Phishing URL** | `fe23_no_https_*` | Poor calibration on scheme-less | **Blocked** (`FPR=1.0000`) | Needs extractor update | **Research only** |
| **Phishing Email** | `enron_spam_linear_svm` | Spam only (`AUC=0.9991`) | N/A for phishing | Ready for TF-IDF | **Blocked for phishing** |
| **Network CICIDS** | `multiyear_lightgbm / xgboost` | Within-year `AUC=0.9736 / 0.9731` | `0.032–0.035` | **Blocked** (`67/78` match; silent zero-fill) | **Research only** |
| **Network CICIDS** | `no_tcp_win_75_lgbm` | Cross-year `AUC=0.7847` | `F1=0.0441` @ `0.5` | **Blocked** (`75` vs `78`) | **Research only** |
| **Malware PE** | `ember17_xgboost / lightgbm` | 1-yr drift `AUC=0.9583 / 0.9624` | `0.0366` (XGB @ `0.903`) | Ready (PE only) | **Alert-only / human-review (auto-block blocked)** |
