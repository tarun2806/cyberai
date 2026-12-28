# Production Compatibility Assessment

## Existing `PhishingAgent.decide()` Contract
```python
vect = tfidf.transform([features['email_text'].lower()])
p_score = float(model.predict_proba(vect)[0][1])
```

## Candidate Interface Verification

| Artifact | Estimator | Combined Size (vec + model) | Latency | Interface | Drop-In Status |
|---|---|---:|---:|---|---|
| `tfidf_logreg_w12_meajor.pkl` | `tfidf_logreg_w12` | 921.0 KB | 742.20 ms/1k | `.predict_proba(vect)[:, 1]` | Compatible |
| `tfidf_linsvm_cal_w12_meajor.pkl` | `tfidf_linsvm_cal_w12` | 1.21 MB | 631.82 ms/1k | `.predict_proba(vect)[:, 1]` | Compatible |
| `tfidf_mnb_w12_meajor.pkl` | `tfidf_mnb_w12` | 1.36 MB | 737.94 ms/1k | `.predict_proba(vect)[:, 1]` | Compatible |

## Production Safeguards

- All candidate artifacts are isolated under `artifacts/training_candidates/email_phase/models/`.
- Production artifacts (`phishing_email_logistic_v2.pkl`, `phishing_email_tfidf_v2.pkl`) and `artifacts_manifest.json` were **not** modified.
- Promotion requires a separate shadow-evaluation phase on modern, timestamp-matched enterprise ham/phishing emails.
