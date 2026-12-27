# CyberAI — Phase 3 Overall Model Comparison & Recommendations

- **Date (UTC):** 2026-12-27
- **Hardware:** `16` CPU cores, `16 GB` RAM, `469 GiB` free disk
- **Production Safety:** **Zero production artifacts, APIs, frontend, or live contracts modified.**

| Module | Best Candidate | Internal Val AUC / F1 | **External / Cross-Year AUC / F1** | Recommendation |
|---|---|---|---|---|
| **Phishing URL (compat 8-feat)** | `phishing_url_core8_lightgbm.joblib` | `0.8580` / `0.7493` | **`0.7901`** (`urlset13`) | Ready for shadow comparison vs. prod `phishing_url_xgboost_v2` |
| **Phishing URL (research 24-feat)** | `phishing_url_fe24_xgboost.joblib` | `0.9989` / `0.9981` | `0.7015` (`urlset13`) | **Hold** — over-relies on `is_https` scheme bias in `PhiUSIIL` |
| **Email Spam/Ham Baseline** | `enron_spam_tfidf_linear_svm_calibrated.joblib` | `0.9993` / `0.9904` | `0.9991` / `0.9860` (test) | **Hold** — spam vs. ham only (`NOT` targeted phishing) |
| **Malware PE (`2,381`-dim)** | `malware_pe_ember17_lightgbm.joblib` | `0.9992` / `0.9897` | **`0.9624` / `0.8812`** (2018 test) | Benchmark baseline; keep prod `malware_lightgbm_2026_08` (trained on 2018) |
| **Network CICIDS (`77`-feat)** | `network_cicids77_random_forest.joblib` (AUC) / `lightgbm` (F1) | `0.9999` / `0.9941` | **`0.7874` / `0.0263`** (2018 x-year) | **Hold** — severe cross-year domain shift & `67/78` schema mismatch |

## Next Steps (Awaiting User Approval)
1. **Phishing URL:** Shadow-test `core8` LightGBM against current production XGBoost; ablate `is_https` from `fe24` and validate on fresh URL feeds.
2. **Phishing Email:** Source genuine modern phishing emails before replacing `phishing_email_logistic_v2.pkl`.
3. **Malware PE:** Train a deduplicated EMBER 2018 full-scale candidate (excluding the 50k overlap if evaluating on 2017) and add non-PE detectors later.
4. **Network:** Drop OS-specific shortcut features (`Init Fwd/Bwd Win Bytes`), train on multi-year data (`2017 + 2018` with leave-one-attack-day-out CV), calibrate threshold on target domain, and align `NetworkAgent` telemetry contract.
