# CyberAI — Network Anomaly Model Training Report (Phase 3)

- **Feature Contract:** Independent `77`-feature CICIDS schema (`network_cicids_77feat_contract.json`) — **NOT compatible with production `78`-feature scaler** (`67/78` match).
- **Primary Evaluation:** Trained on full `CICIDS2017` (`1,851,048` train / `462,762` val), evaluated cross-year on **`CSE-CIC-IDS2018` (`1,000,000` flows across 10 attack days; zero capture overlap)**.
- **CTU-13 Status:** Skipped as optional separate benchmark (`0/78` incompatible schema; `95.61%` Background; `dtos` missingness documented in `ctu13_missing_value_analysis.md`).
- **Seed:** `42` | **Total Runtime:** `116.69s`

| Model | Fit (s) | 2017 Val AUC / F1 | **2018 Cross-Year AUC / F1** | 2018 FPR / FNR | 2018 Confusion Matrix |
|---|---:|---|---|---|---|
| **LightGBM** | 32.17 | `1.0000` / `0.9971` | `0.7273` / `0.0390` | `0.0003` / `0.9801` | `[[801223, 249], [194574, 3954]]` |
| **XGBoost** | 34.92 | `1.0000` / `0.9967` | `0.7320` / `0.0380` | `0.0007` / `0.9806` | `[[800894, 578], [194676, 3852]]` |
| **Random Forest (best x-year AUC)** | 15.93 | `0.9999` / `0.9941` | **`0.7874` / `0.0263`** | `0.0001` / `0.9867` | `[[801370, 102], [195881, 2647]]` |
| IsolationForest *(benign-only)* | 2.43 | `0.8822` / `0.5611` | `0.4765` / `0.0246` | `0.0530` / `0.9849` | `[[759005, 42467], [195527, 3001]]` |

## Per-Attack-Category Recall on `CSE-CIC-IDS2018` (`threshold=0.5`)
- **High cross-year recall (XGBoost):** `DoS attacks-Slowloris` (`95.9%`), `DoS attacks-SlowHTTPTest` (`100%`, n=11), `FTP-BruteForce` (`100%`, n=8), `DoS attacks-GoldenEye` (`35.1%`).
- **Near-zero cross-year recall:** `DDOS attack-HOIC` (`0.0%`), `SSH-Bruteforce` (`0.0%`), `Bot` (`0.01%`), `DDoS attacks-LOIC-HTTP` (`0.06%`), `Infiltration` (`0.39%`).

## Critical Finding — Lab-Environment Shortcut Learning
LightGBM split heavily on `Init Fwd Win Bytes` (`3,420`) and `Init Bwd Win Bytes` (`2,010`) — OS/TCP-stack window sizes that differ across lab environments (`2017` vs. `2018`). **Within-dataset `AUC = 1.0000` massively overstates real-world generalization.** Do **not** promote to production without domain-invariant feature selection, multi-environment training, and live telemetry schema alignment.
