# Production Model Comparison

| Model | Vocab | `trec7` ROC-AUC | `Nazario_5` ROC-AUC | `Nazario_5` F1 @ `0.50` | `Nazario_5` FPR @ `0.50` | `Nazario_5` FNR @ `0.50` | `Nazario_5` 0-Vec |
|---|---:|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | `41` | `0.5277` | `0.8255` | 0.7766 | 24.25% | 21.77% | `21.94%` |
| `tfidf_logreg_w12` | `20,000` | `0.9658` | 0.9375 | 0.8147 | 4.61% | 28.23% | `0.00%` |
| `tfidf_linsvm_cal_w12` | `20,000` | `0.9576` | 0.9354 | 0.7625 | 3.74% | 36.17% | `0.00%` |

## Assessment
`tfidf_logreg_w12` decisively outperforms the `41`-word production baseline on historical and cross-corpus benchmarks, but **cannot be promoted** until validated on real `2023–2026` paired corporate/personal email data.
