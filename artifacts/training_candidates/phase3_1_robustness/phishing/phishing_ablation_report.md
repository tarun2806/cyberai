# CyberAI — Phase 3.1 Phishing URL `is_https` Shortcut & Ablation Report

- **Date (UTC):** 2026-12-27 | **Seed:** `42` | **Runtime:** `170.36s`
- **Results JSON:** `artifacts/training_candidates/phase3_1_robustness/phishing/phishing_ablation_results.json`

## 1. Smoking-Gun Shortcut Audit
| Dataset | `label=0` (Legit) `is_https` Mean | `label=1` (Phish) `is_https` Mean |
|---|---:|---:|
| **`PhiUSIIL` (train)** | **`1.00000`** (`94,341 / 94,341`!) | `0.48972` (`34,444 / 70,334`) |
| **`urlset_legacy_2013`** | `0.00000` (`0 / 47,843`) | `0.00000` (`0 / 46,822`) |

Literally **100%** of legitimate URLs in `PhiUSIIL` carry `https://`, creating a massive collection-bias shortcut that breaks on scheme-less URLs (`urlset_legacy_2013`) and modern HTTPS phishing sites.

## 2. Controlled Ablation Results

| Feature Set | Model | `PhiUSIIL` Test F1 / AUC / FPR | **External `urlset13` AUC / F1** |
|---|---|---:|---:|
| `core8` (prod-compat) | LightGBM | `0.7551` / `0.8630` / `0.0482` | **`0.7914` / `0.6898`** |
| `core8` (prod-compat) | XGBoost | `0.7532` / `0.8631` / `0.0473` | `0.7881` / `0.6900` |
| `fe24_with_https` | LightGBM | `0.9975` / `0.9984` / `0.0003` | `0.7155` / `0.6619` |
| `fe24_with_https` | XGBoost | `0.9975` / `0.9984` / `0.0003` | `0.7015` / `0.6619` |
| **`fe23_no_https`** | LightGBM | `0.9974` / `0.9985` / `0.0004` | **`0.7751`** (`+0.0596`) / `0.6619` |
| **`fe23_no_https`** | XGBoost | `0.9974` / `0.9984` / `0.0004` | **`0.7788`** (`+0.0773`) / `0.6619` |
| `fe22_no_https_no_dslash` | LightGBM | `0.9974` / `0.9985` / `0.0004` | `0.7751` / `0.6619` |
| `fe21_scheme_agnostic` | LightGBM | `0.9218` / `0.9836` / `0.0106` | `0.7170` / `0.6613` |

## 3. Conclusion
Removing `is_https` recovered **`+0.0773` external AUC** (`XGBoost`) with **zero loss on `PhiUSIIL` test** (`F1 = 0.9974`, `AUC = 0.9984`). `core8` LightGBM remains the strongest external scheme-less generalizer (`AUC = 0.7914`) and is the only candidate matching `PhishingAgent._extract_url_features()` verbatim.
