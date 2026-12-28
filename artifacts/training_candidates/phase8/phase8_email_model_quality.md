# Phase 8 — Email Model Quality Audit

- **Classification:** `FAIL` (Production email model NOT production-ready; retained unchanged pending real phishing-email dataset)
- **Empirical Zero-Vector Coverage Test (`phishing_email_tfidf_v2.pkl`, `41`-word vocab):**

| Category | Samples | Zero-Vector Count | Zero-Vector % | Mean Prob | Min / Max Prob | Latency |
|---|---:|---:|---:|---:|---|---:|
| `legit_business` | 8 | 6 | **`75.0%`** | `0.464` | `0.049` / **`0.877`** (FP!) | `3.87 ms` |
| `realistic_phishing` | 8 | 6 | **`75.0%`** | `0.512` | `0.428` / `0.880` | `1.39 ms` |
| `spam` | 4 | 4 | **`100.0%`** | `0.464` | `0.464` / `0.464` | `1.04 ms` |
| `ambiguous` | 4 | 4 | **`100.0%`** | `0.464` | `0.464` / `0.464` | `1.01 ms` |
| **OVERALL** | **24** | **20** | **`83.3%`** | — | — | — |

- **Candidate Benchmark (Phase 3, NOT promoted):** `enron_spam_tfidf_linear_svm_calibrated` (`98.65%` accuracy, `F1=0.986`, `AUC=0.999`) is **spam/ham only**, not targeted phishing.
- **Recommendation:** Acquire a labeled modern phishing-email corpus before replacing `phishing_email_logistic_v2.pkl`.
