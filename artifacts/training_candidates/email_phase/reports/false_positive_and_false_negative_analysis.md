# False Positive and False Negative Analysis (Regime B: Nazario_5)

Aggregate, PII-free structural profiles only — no raw email content is included.

## `production_v2_baseline`

| Outcome | Count | Median Chars | Median Words | Has Subject | Has URL Token | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|
| `TP` | 1,222 | 828 | 120 | 100.0% | 16.6% | 0.9267 |
| `TN` | 1,134 | 991 | 149 | 100.0% | 46.6% | 0.2828 |
| `FP` | 363 | 1355 | 203 | 100.0% | 64.2% | 0.8770 |
| `FN` | 340 | 608 | 79 | 100.0% | 16.8% | 0.3281 |

## `tfidf_logreg_w12`

| Outcome | Count | Median Chars | Median Words | Has Subject | Has URL Token | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|
| `TP` | 1,121 | 778 | 110 | 100.0% | 16.8% | 0.8158 |
| `TN` | 1,428 | 1058 | 158 | 100.0% | 49.6% | 0.0739 |
| `FP` | 69 | 2845 | 384 | 100.0% | 76.8% | 0.7441 |
| `FN` | 441 | 762 | 102 | 100.0% | 16.3% | 0.2483 |

## `tfidf_linsvm_cal_w12`

| Outcome | Count | Median Chars | Median Words | Has Subject | Has URL Token | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|
| `TP` | 997 | 801 | 116 | 100.0% | 16.4% | 0.8351 |
| `TN` | 1,441 | 1059 | 158 | 100.0% | 49.9% | 0.0470 |
| `FP` | 56 | 3096 | 390 | 100.0% | 76.8% | 0.7580 |
| `FN` | 565 | 716 | 96 | 100.0% | 17.2% | 0.2215 |

## `tfidf_mnb_w12`

| Outcome | Count | Median Chars | Median Words | Has Subject | Has URL Token | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|
| `TP` | 473 | 815 | 116 | 100.0% | 16.5% | 0.7589 |
| `TN` | 1,464 | 1071 | 162 | 100.0% | 50.3% | 0.0260 |
| `FP` | 33 | 2823 | 382 | 100.0% | 75.8% | 0.7689 |
| `FN` | 1,089 | 755 | 106 | 100.0% | 16.7% | 0.1695 |
