# CyberAI — Phase 3.2 Phishing URL Candidate Verification

- **SHA-256 Checksums, Determinism & `is_https` Absence:** All `3/3` PASS
- **Split Integrity:** `0` cross-split URL leaks, `0` cross-split host leaks; `urlset_legacy_2013` untouched during training.

| Candidate | Features | External `urlset13` AUC (95% CI) | External FPR@0.5 | External F1@0.5 | `is_https` Absent | Status |
|---|---:|---|---:|---:|---|---|
| `core8_lightgbm` | 8 | **`0.7914`** `[0.7864, 0.7945]` | **`0.7741`** | `0.6898` | Yes | `SHADOW_EVALUATION_ELIGIBLE` *(on scheme-present URLs only)* |
| `fe23_no_https_lightgbm` | 23 | `0.7751` `[0.7698, 0.7785]` | **`1.0000`** | `0.6619` | Verified | `BLOCKED_GENERALIZATION` |
| `fe23_no_https_xgboost` | 23 | `0.7788` `[0.7728, 0.7810]` | **`1.0000`** | `0.6619` | Verified | `BLOCKED_GENERALIZATION` |

> **Critical Calibration Finding:** Even after removing `is_https`, `fe23` predicts phishing for **100%** of scheme-less `urlset_legacy_2013` URLs (`FPR = 1.0000`) at `thr=0.5`, and `core8` hits `FPR = 0.7741`. Neither should be evaluated on raw scheme-less domains without URL normalization (`https://`) or modern external feed calibration. Legacy 2013 data is **not** proof of modern real-world phishing performance.
