# Data Leakage and Duplicate Audit

## 1. Deduplication Controls

| Check | Count / Result | Action |
|---|---:|---|
| MeAJOR intra-dataset normalized-body duplicates | 5,728 | Removed (`keep="first"`) |
| MeAJOR label conflicts on identical body hash | 9 unique (69 rows) | Dropped all conflicting rows |
| MeAJOR ↔ Nazario_5 normalized-body overlap | 22 | Excluded from MeAJOR training |
| MeAJOR ↔ Nazario_5 shared non-empty subjects | 366 | Diagnostic only (common generic subjects) |
| `Nazario.csv` overlap with `Nazario_5` | 1,527 / 1,527 | Excluded (100% single-class phishing subset) |
| Regime A train/test body overlap (`trec5+6` vs `trec7`) | **0** | Verified by assertion |
| Regime B train/test body overlap (`MeAJOR` vs `Nazario_5`) | **0** | Verified by assertion |

## 2. Vectorizer Leakage Prevention

- All TF-IDF vocabularies were fit **exclusively on the training partition** of each regime.
- Production artifacts (`phishing_email_tfidf_v2.pkl`, `phishing_email_logistic_v2.pkl`) were loaded strictly read-only.
