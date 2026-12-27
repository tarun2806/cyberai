# CyberAI — Phase 3.2 Network Multi-Year Candidate Verification

- **SHA-256 Checksums & Determinism:** All `3/3` PASS
- **Holdout Test:** `CSE-CIC-IDS2018` `40%` holdout (`480,000` flows) — untouched during fit/val/threshold selection.
- **Disclosure:** Multi-year models include the remaining `60%` of 2018 flows (same capture days, random stratified split), so they reflect **within-year held-out generalization**, NOT unseen-day generalization. Correlated flows also narrow bootstrap CIs.

| Candidate | Features | Holdout 2018 AUC (95% CI) | FPR@0.5 | F1@0.5 | Status |
|---|---:|---|---:|---:|---|
| `multiyear_lightgbm` | 77 | **`0.9736`** `[0.9709, 0.9742]` | `0.0347` | `0.8615` | `BLOCKED_SCHEMA` |
| `multiyear_xgboost` | 77 | `0.9731` `[0.9701, 0.9735]` | **`0.0320`** | **`0.8647`** | `BLOCKED_SCHEMA` |
| `no_tcp_win_75_lgbm` *(2017→2018)* | 75 | `0.7847` `[0.7755, 0.7857]` | `0.0009` | `0.0441` | `RESEARCH_CANDIDATE` |

**Blocker:** `77`-feature schema is incompatible with the production `78`-feature scaler (`67/78` verbatim match).
