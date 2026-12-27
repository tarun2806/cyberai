# CyberAI — Phase 3.2 Final Independent Verification Report

- **Final Status:** **`PHASE 3.2 COMPLETE — SOME CANDIDATES BLOCKED`**
- **Checksums & Determinism:** `8 / 8` shortlisted models independently reloaded, SHA-256 verified, and bit-identical deterministic prediction confirmed.
- **Production Safety:** **Zero production code, APIs, frontend, models, scalers, or datasets modified.**

## Module Decisions
1. **Phishing URL:** `core8_lightgbm` is `SHADOW_EVALUATION_ELIGIBLE` (only model matching `PhishingAgent._extract_url_features()` verbatim; strong ranking `AUC=0.7914`, but high `FPR=0.7741` on scheme-less legacy URLs — shadow-test on real scheme-present URLs first). `fe23_no_https_*` are `BLOCKED_GENERALIZATION` (`FPR = 1.0000` on scheme-less URLs at `thr=0.5`).
2. **Network CICIDS:** `multiyear_lightgbm` & `multiyear_xgboost` are strongly reproducible (`AUC=0.9736 / 0.9731`, `F1=0.8615 / 0.8647`) but **`BLOCKED_SCHEMA`** (`77`-feat vs. production `78`-feat scaler). `no_tcp_win_75_lgbm` remains a `RESEARCH_CANDIDATE`.
3. **Malware PE:** `ember17_lightgbm` & `ember17_xgboost` are leak-free, reproducible `RESEARCH_CANDIDATE`s (`0` overlap, `AUC=0.9624 / 0.9583`, `FPR=0.1002 / 0.0914` at val-selected `FPR≤0.5%` thresholds). Keep production `malware_lightgbm_2026_08`.

Stopped here. No production changes or deployments performed.
