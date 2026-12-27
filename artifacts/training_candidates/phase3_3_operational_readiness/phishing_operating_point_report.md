# CyberAI — Phase 3.3 Phishing URL Operating-Point Report

## 1. Population Audit (Scheme Presence)
| Population | With Scheme (`://`) | Without Scheme | Class Distribution (`0` / `1`) |
|---|---:|---:|---|
| `PhiUSIIL` val | **34,699 (100.00%)** | **0 (0.00%)** | `20,147` / `14,552` |
| `urlset_legacy_2013` | **12 (0.01%)** | **94,653 (99.99%)** | `47,843` / `46,822` |

## 2. Validation-Frozen Threshold Sweep → Untouched `urlset_legacy_2013`

| Candidate | Val Target FPR | Frozen Thr | Ext FPR | Ext Recall | Ext Precision | Ext F1 |
|---|---:|---:|---:|---:|---:|---:|
| `core8_lightgbm` | 5.0% | `0.4860` | `0.7775` | `0.9443` | — | `0.6896` |
| `core8_lightgbm` | 2.0% | `0.6303` | `0.7442` | `0.9342` | — | `0.6934` |
| `core8_lightgbm` | 1.0% | `0.7562` | `0.7126` | `0.9227` | — | `0.6962` |
| `core8_lightgbm` | 0.5% | `0.8829` | `0.6774` | `0.9075` | — | `0.6982` |
| `core8_lightgbm` | 0.1% | `0.9797` | **`0.5495`** | `0.8493` | — | `0.7046` |
| `fe23_no_https_lightgbm` | 0.1% | `0.3272` | **`1.0000`** | `1.0000` | — | `0.6619` |
| `fe23_no_https_xgboost` | 0.1% | `0.3092` | **`1.0000`** | `1.0000` | — | `0.6619` |

## 3. Operational Scope Verdict
- **Scheme-less URLs:** **BLOCKED** for all three candidates (`ext_fpr = 55%–100%` even at `val_target_fpr = 0.1%`).
- **Scheme-present URLs:** `core8_lightgbm` is eligible for a **separate alert-only / shadow-evaluation proposal** (exact match to `PhishingAgent._extract_url_features()`). Never normalize away missing schemes silently without logging it.
