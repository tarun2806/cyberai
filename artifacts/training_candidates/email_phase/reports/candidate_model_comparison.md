# Candidate Model Comparison

Environment: Python `3.14.0`, scikit-learn `1.8.0`, numpy `2.4.0`, pandas `2.3.3`, seed `42`

## Regime A — MeAJOR Source-Separated (`trec5+trec6` → `trec7`)
Train: **60,171** | Test: **42,693** | Vocab: **20,000**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | FPR | FNR | Brier | Log Loss | 0-Vec Rate | Latency (ms/1k) | Vocab |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | 0.4898 | 0.5837 | 0.2381 | 0.3383 | 0.5277 | 0.5678 | 20.55% | 76.19% | 0.3166 | 0.9675 | 50.77% | 94.28 | 41 |
| `tfidf_logreg_w12` | 0.8908 | 0.9062 | 0.8929 | 0.8995 | 0.9658 | 0.9719 | 11.18% | 10.71% | 0.0750 | 0.2407 | 0.01% | 269.08 | 20000 |
| `tfidf_linsvm_cal_w12` | 0.8841 | 0.9208 | 0.8625 | 0.8907 | 0.9576 | 0.9676 | 8.98% | 13.75% | 0.0830 | 0.2723 | 0.01% | 263.50 | 20000 |
| `tfidf_mnb_w12` | 0.8351 | 0.9346 | 0.7515 | 0.8331 | 0.9525 | 0.9610 | 6.36% | 24.85% | 0.1194 | 0.4236 | 0.01% | 257.93 | 20000 |

### Confusion Matrices (Regime A)
| Model | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| `production_v2_baseline` | 15,344 | 3,970 | 17,812 | 5,567 |
| `tfidf_logreg_w12` | 17,154 | 2,160 | 2,503 | 20,876 |
| `tfidf_linsvm_cal_w12` | 17,579 | 1,735 | 3,215 | 20,164 |
| `tfidf_mnb_w12` | 18,085 | 1,229 | 5,809 | 17,570 |

## Regime B — Cross-Dataset Independent (`MeAJOR` → `Nazario_5`)
Train: **102,864** | Test: **3,059** | Vocab: **20,000**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | FPR | FNR | Brier | Log Loss | 0-Vec Rate | Latency (ms/1k) | Vocab |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | 0.7702 | 0.7710 | 0.7823 | 0.7766 | 0.8255 | 0.8448 | 24.25% | 21.77% | 0.1961 | 0.6090 | 21.94% | 218.46 | 41 |
| `tfidf_logreg_w12` | 0.8333 | 0.9420 | 0.7177 | 0.8147 | 0.9375 | 0.9327 | 4.61% | 28.23% | 0.1241 | 0.3944 | 0.00% | 742.20 | 20000 |
| `tfidf_linsvm_cal_w12` | 0.7970 | 0.9468 | 0.6383 | 0.7625 | 0.9354 | 0.9324 | 3.74% | 36.17% | 0.1476 | 0.4797 | 0.00% | 631.82 | 20000 |
| `tfidf_mnb_w12` | 0.6332 | 0.9348 | 0.3028 | 0.4574 | 0.8893 | 0.8777 | 2.20% | 69.72% | 0.2748 | 1.0795 | 0.00% | 737.94 | 20000 |

### Confusion Matrices (Regime B)
| Model | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| `production_v2_baseline` | 1,134 | 363 | 340 | 1,222 |
| `tfidf_logreg_w12` | 1,428 | 69 | 441 | 1,121 |
| `tfidf_linsvm_cal_w12` | 1,441 | 56 | 565 | 997 |
| `tfidf_mnb_w12` | 1,464 | 33 | 1,089 | 473 |

## Regime C — Diagnostic `Nazario_5` 80/20 (**TEMPORALLY CONFOUNDED**)
> Do **not** cite Regime C metrics as unbiased real-world performance.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | FPR | FNR | Brier | Log Loss | 0-Vec Rate | Latency (ms/1k) | Vocab |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `tfidf_logreg_w12` | 0.9935 | 0.9905 | 0.9968 | 0.9936 | 0.9994 | 0.9995 | 1.00% | 0.32% | 0.0170 | 0.1024 | 0.00% | 462.57 | N/A |
| `tfidf_linsvm_cal_w12` | 0.9935 | 0.9905 | 0.9968 | 0.9936 | 0.9996 | 0.9996 | 1.00% | 0.32% | 0.0067 | 0.0263 | 0.00% | 366.53 | N/A |
| `tfidf_mnb_w12` | 0.9935 | 0.9874 | 1.0000 | 0.9937 | 0.9995 | 0.9995 | 1.34% | 0.00% | 0.0053 | 0.0260 | 0.00% | 315.28 | N/A |
