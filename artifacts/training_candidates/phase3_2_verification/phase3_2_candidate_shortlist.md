# CyberAI — Phase 3.2 Final Candidate Shortlist

| Module | Candidate | External AUC | External FPR | External F1 | Validation Protocol | Status |
|---|---|---:|---:|---:|---|---|
| **Phishing URL** | `core8_lightgbm` | **`0.7914`** | `0.7741` *(scheme-less)* | `0.6898` | Domain-grouped + external `urlset13` | `SHADOW_EVALUATION_ELIGIBLE` |
| **Phishing URL** | `fe23_no_https_lightgbm` | `0.7751` | `1.0000` *(scheme-less)* | `0.6619` | Domain-grouped + external `urlset13` | `BLOCKED_GENERALIZATION` |
| **Phishing URL** | `fe23_no_https_xgboost` | `0.7788` | `1.0000` *(scheme-less)* | `0.6619` | Domain-grouped + external `urlset13` | `BLOCKED_GENERALIZATION` |
| **Network CICIDS** | `multiyear_lightgbm` | **`0.9736`** | `0.0347` | `0.8615` | 2017+2018 train → 2018 40% holdout | `BLOCKED_SCHEMA` |
| **Network CICIDS** | `multiyear_xgboost` | `0.9731` | **`0.0320`** | **`0.8647`** | 2017+2018 train → 2018 40% holdout | `BLOCKED_SCHEMA` |
| **Network CICIDS** | `no_tcp_win_75_lgbm` | `0.7847` | `0.0009` | `0.0441` | Strict cross-year `2017 → 2018` | `RESEARCH_CANDIDATE` |
| **Malware PE** | `ember17_lightgbm` | **`0.9624`** | `0.1002` | **`0.8987`** | `2017 → 2018` (0 overlap, val thr `0.7678`) | `RESEARCH_CANDIDATE` |
| **Malware PE** | `ember17_xgboost` | `0.9583` | **`0.0914`** | `0.8942` | `2017 → 2018` (0 overlap, val thr `0.7452`) | `RESEARCH_CANDIDATE` |

*(No live shadow deployment or production replacement is authorized by Phase 3.2.)*
