# Production Model Comparison

## Baseline Read-Only Artifacts Checked
- `phishing_email_baseline.pkl`: SHA-256 match = **True** (`facf9d1e78365263...`)
- `phishing_email_logistic_v2.pkl`: SHA-256 match = **True** (`60f764d4b4ca2089...`)
- `phishing_email_tfidf.pkl`: SHA-256 match = **True** (`11e3b121247401db...`)
- `phishing_email_tfidf_v2.pkl`: SHA-256 match = **True** (`4f3255e28cc02d7c...`)

## Side-by-Side Comparison

| Benchmark | Production v2 (`41` words) | Best Candidate | Candidate Vocab | Prod 0-Vec | Cand 0-Vec | Prod ROC-AUC | Cand ROC-AUC | Prod F1 | Cand F1 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Regime A (`trec7` held-out) | `production_v2_baseline` | `tfidf_logreg_w12` | 20,000 | 50.77% | 0.01% | 0.5277 | 0.9658 | 0.3383 | 0.8995 |
| Regime B (`Nazario_5` cross-dataset) | `production_v2_baseline` | `tfidf_logreg_w12` | 20,000 | 21.94% | 0.00% | 0.8255 | 0.9375 | 0.7766 | 0.8147 |

## Assessment

The existing production v2 model suffers severe vocabulary starvation (`41` tokens). Replacing it with a `20,000`-token candidate trained on deduplicated MeAJOR dramatically improves vocabulary coverage and ranking metrics across both `trec7` and `Nazario_5`. However, promotion remains **blocked pending modern independent validation data**.
