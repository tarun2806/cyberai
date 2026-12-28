# Modern Candidate Training & Validation-Only Threshold Results

> **Threshold Selection Rule:** All thresholds were swept and selected **exclusively on held-out `MeAJOR trec7` validation data**. `Nazario_5` was untouched during selection.

No new contemporary training experiment (Regime C) was run because no qualifying 2023–2026 real paired dataset met the acceptance criteria.

## `tfidf_logreg_w12` — Held-Out `trec7` Validation Sweep

ROC-AUC: **0.9658** | PR-AUC: **0.9719** | Brier: **0.0750**

| Threshold | Precision | Recall | F1 | FPR | FNR | TN | FP | FN | TP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.15` | 0.8253 | 0.9792 | 0.8957 | 25.09% | 2.08% | 14,468 | 4,846 | 486 | 22,893 |
| `0.20` | 0.8491 | 0.9701 | 0.9055 | 20.87% | 2.99% | 15,283 | 4,031 | 700 | 22,679 |
| `0.25` | 0.8632 | 0.9596 | 0.9089 | 18.40% | 4.04% | 15,760 | 3,554 | 944 | 22,435 |
| `0.30` | 0.8736 | 0.9475 | 0.9090 | 16.59% | 5.25% | 16,109 | 3,205 | 1,228 | 22,151 |
| `0.35` | 0.8831 | 0.9346 | 0.9081 | 14.97% | 6.54% | 16,422 | 2,892 | 1,530 | 21,849 |
| `0.40` | 0.8916 | 0.9215 | 0.9063 | 13.55% | 7.85% | 16,696 | 2,618 | 1,835 | 21,544 |
| `0.50` | 0.9062 | 0.8929 | 0.8995 | 11.18% | 10.71% | 17,154 | 2,160 | 2,503 | 20,876 |

- Validation-selected **High-Recall (`FNR ≤ 5%`)** threshold: **`0.25`**
- Validation-selected **Low-FPR (`FPR ≤ 5%`)** threshold: **`0.5`**

## `tfidf_linsvm_cal_w12` — Held-Out `trec7` Validation Sweep

ROC-AUC: **0.9576** | PR-AUC: **0.9676** | Brier: **0.0830**

| Threshold | Precision | Recall | F1 | FPR | FNR | TN | FP | FN | TP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.15` | 0.8235 | 0.9521 | 0.8832 | 24.70% | 4.79% | 14,543 | 4,771 | 1,119 | 22,260 |
| `0.20` | 0.8478 | 0.9378 | 0.8906 | 20.37% | 6.22% | 15,379 | 3,935 | 1,454 | 21,925 |
| `0.25` | 0.8681 | 0.9252 | 0.8957 | 17.01% | 7.48% | 16,028 | 3,286 | 1,749 | 21,630 |
| `0.30` | 0.8847 | 0.9136 | 0.8990 | 14.41% | 8.64% | 16,531 | 2,783 | 2,019 | 21,360 |
| `0.35` | 0.8971 | 0.9014 | 0.8992 | 12.51% | 9.86% | 16,898 | 2,416 | 2,306 | 21,073 |
| `0.40` | 0.9065 | 0.8896 | 0.8980 | 11.11% | 11.04% | 17,169 | 2,145 | 2,581 | 20,798 |
| `0.50` | 0.9208 | 0.8625 | 0.8907 | 8.98% | 13.75% | 17,579 | 1,735 | 3,215 | 20,164 |

- Validation-selected **High-Recall (`FNR ≤ 5%`)** threshold: **`0.15`**
- Validation-selected **Low-FPR (`FPR ≤ 5%`)** threshold: **`0.5`**
