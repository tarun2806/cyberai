# Independent Evaluation Results (Cross-Dataset: MeAJOR → Nazario_5)

## Key Headline (Unbiased Cross-Corpus Transfer)

| Metric | Production v2 (41-word) | Best Candidate (`tfidf_logreg_w12`) | Delta |
|---|---:|---:|---:|
| ROC-AUC | 0.8255 | 0.9375 | +0.1120 |
| PR-AUC | 0.8448 | 0.9327 | +0.0879 |
| F1 | 0.7766 | 0.8147 | +0.0381 |
| Recall | 0.7823 | 0.7177 | -0.0647 |
| FPR | 24.25% | 4.61% | -19.64 pp |
| FNR | 21.77% | 28.23% | +6.47 pp |
| Brier Score | 0.1961 | 0.1241 | -0.0720 |
| Zero-Vector Rate | 21.94% | 0.00% | -21.94 pp |
| Vocabulary Size | 41 | 20,000 | +19,959 |

## Caveat

Even under strict cross-corpus evaluation, `Nazario_5` still mixes 2001–2008 legitimate emails with 2015–2022 phishing emails. Strong discrimination on `Nazario_5` is **not** proof of readiness against 2024–2026 enterprise phishing or benign modern SaaS notifications.
