# CyberAI — Phase 3.1 Network Cross-Year Generalization Report

- **Date (UTC):** 2026-12-27 | **Seed:** `42` | **Runtime:** `205.24s`
- **Results JSON:** `artifacts/training_candidates/phase3_1_robustness/network/network_ablation_results.json`

## 1. Distribution Shift Audit (`CICIDS2017` vs `CSE-CIC-IDS2018`)
- `Init Fwd Win Bytes`: median **`229.0` (2017) → `8,192.0` (2018)** (`KS = 0.2487`)
- `Init Bwd Win Bytes`: median **`-1.0` (2017) → `149.0` (2018)** (`KS = 0.1993`)
- Top KS-shifted features overall: `Fwd IAT Min` (`0.3566`), `Fwd Packet Length Min` (`0.3514`), `Packet Length Min` (`0.3433`), `Fwd IAT Total` (`0.3194`).

## 2. TCP Window Ablation (`2017 train → 2018 holdout test`)

| Feature Set | Features | 2017 Val AUC | **2018 x-Year AUC / F1@0.5** | Gain vs `base_77` |
|---|---:|---:|---:|---:|
| `base_77` | 77 | `1.0000` | `0.7031` / `0.0285` | — |
| **`no_tcp_win_75`** | 75 | `0.9998` | **`0.7847` / `0.0441`** | **`+0.0816 AUC`** |
| `no_win_no_const_67` | 67 | `0.9998` | `0.7847` / `0.0441` | `+0.0816 AUC` |

## 3. Multi-Year Training (`2017 train + 2018 train → untouched 2018 test`)

| Model | 2018 Test AUC | 2018 Test F1@0.5 | 2018 FPR@0.5 | **2018 Test F1@val1%** |
|---|---:|---:|---:|---:|
| **LightGBM** | **`0.9736`** | `0.8615` | `0.0347` | **`0.8918`** |
| **XGBoost** | `0.9731` | **`0.8647`** | **`0.0320`** | **`0.8922`** |

## 4. IsolationForest `< 0.5` AUC Root Cause (Verified)
- Score orientation is **correct**: on `CICIDS2017` val, attack mean (`-0.1338`) > benign mean (`-0.2720`), giving `AUC = 0.8558`.
- On `CSE-CIC-IDS2018` test, shifted benign traffic (`-0.2537`) scores slightly **higher** than attacks (`-0.2653`), pushing `AUC` to **`0.4708`** (`inverted check: 0.5292`).
- **Conclusion:** Unsupervised benign-only IsolationForest cannot generalize across major lab/OS shifts without recalibrating on target-environment benign traffic.
