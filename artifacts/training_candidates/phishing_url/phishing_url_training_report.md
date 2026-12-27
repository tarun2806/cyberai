# CyberAI — Phishing URL Model Training Report (Phase 3)

- **Dataset:** `data/phishing/processed/url/phiusiil_urls_v1_fe24.parquet` (`164,675` train / `34,699` val / `34,674` test, domain-grouped, `0` leaks)
- **External Benchmark:** `data/phishing/processed/url/urlset_legacy_2013_fe24.parquet` (`94,665` rows, never used in training)
- **Seed:** `42` | **Total Runtime:** `29.38s`

## 1. Results Comparison

| Experiment | Model | Fit (s) | Val F1 / AUC | Test F1 / AUC | Test FPR | External `urlset13` AUC |
|---|---|---:|---|---|---|---|
| **core8** (prod-compat) | Logistic Regression | 0.17 | `0.7166` / `0.8212` | `0.7234` / `0.8255` | `0.0469` | `0.7705` |
| **core8** (prod-compat) | Random Forest | 4.90 | `0.7467` / `0.8531` | `0.7501` / `0.8589` | `0.0533` | `0.7448` |
| **core8** (prod-compat) | **LightGBM (best compat)** | 5.47 | `0.7493` / `0.8580` | **`0.7540` / `0.8630`** | `0.0486` | **`0.7901`** |
| **core8** (prod-compat) | XGBoost | 0.80 | `0.7480` / `0.8576` | `0.7532` / `0.8631` | `0.0473` | `0.7881` |
| **fe24** (research) | Logistic Regression | 0.33 | `0.9968` / `0.9990` | `0.9961` / `0.9983` | `0.0001` | `0.6179` |
| **fe24** (research) | Random Forest | 5.88 | `0.9979` / `0.9990` | `0.9976` / `0.9984` | `0.0004` | `0.6310` |
| **fe24** (research) | LightGBM | 3.03 | `0.9978` / `0.9982` | `0.9975` / `0.9984` | `0.0003` | `0.7012` |
| **fe24** (research) | XGBoost | 0.89 | `0.9981` / `0.9989` | `0.9975` / `0.9984` | `0.0003` | `0.7015` |

## 2. Critical Scientific Finding — `is_https` Dataset-Bias Shortcut

- `fe24` looks near-perfect on `PhiUSIIL` test (`F1 = 0.9975`, `AUC = 0.9984`, `FPR = 0.0003`), **but** drops to **`AUC = 0.7015`** on `urlset_legacy_2013` (worse than `core8` LightGBM at **`AUC = 0.7901`**!).
- Root cause: `PhiUSIIL` legitimate URLs almost always include `https://` while phishing URLs use `http://`, creating a brittle `is_https` shortcut that breaks on scheme-less URLs (like `urlset_legacy_2013`) and modern HTTPS phishing sites.
- **Best production-compatible candidate:** **`phishing_url_core8_lightgbm.joblib`** (or `xgboost` for 7× faster training). Before promoting any `fe24` model, retrain with `is_https` ablated/regularized and evaluate on fresh live phishing URLs.
