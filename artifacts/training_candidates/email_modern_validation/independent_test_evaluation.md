# Independent Cross-Dataset Evaluation (`Nazario_5`, Frozen Thresholds)

> **Important:** `Nazario_5` (`2001–2008` legitimate vs `2015–2022` phishing) is **cross-dataset** relative to `MeAJOR`, NOT contemporary `2023–2026`. Thresholds shown below were frozen from `trec7` validation ONLY.

## Frozen Operating-Point Results

| Model | Operating Point | Threshold | Precision | Recall | F1 | FPR | FNR |
|---|---|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | Default | `0.50` | 0.7710 | 0.7823 | 0.7766 | 24.25% | 21.77% |
| `tfidf_logreg_w12` | Default | `0.50` | 0.9420 | 0.7177 | 0.8147 | 4.61% | 28.23% |
| `tfidf_logreg_w12` | Val High-Recall (`FNR≤5%`) | `0.25` | 0.8779 | 0.8560 | 0.8668 | 12.42% | 14.40% |
| `tfidf_logreg_w12` | Val Low-FPR (`FPR≤5%`) | `0.50` | 0.9420 | 0.7177 | 0.8147 | 4.61% | 28.23% |
| `tfidf_linsvm_cal_w12` | Default | `0.50` | 0.9468 | 0.6383 | 0.7625 | 3.74% | 36.17% |
| `tfidf_linsvm_cal_w12` | Val High-Recall (`FNR≤5%`) | `0.15` | 0.8680 | 0.8630 | 0.8655 | 13.69% | 13.70% |

## Summary
Lowering the threshold using **validation-only** `trec7` (`0.25`) substantially reduces `tfidf_logreg_w12` FNR from **28.23%** down to **14.40%**, at the cost of raising FPR from **4.61%** to **12.42%**.
