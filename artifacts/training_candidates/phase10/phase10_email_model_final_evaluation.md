# Phase 10 — Email Model Final Evaluation (`BLK-8-001`)
- **Classification:** `FAIL` (Not production-ready; existing artifact retained unchanged)
- Production `phishing_email_logistic_v2.pkl` + `phishing_email_tfidf_v2.pkl` (`41`-word vocab): **`20/24` (`83.3%`) zero vectors** on realistic evaluation set (constant intercept `0.464`; 1 legit business FP at `0.877`).
- Enron-Spam 5,000-word TF-IDF candidate: **`0/24` (`0.0%`) zero vectors**, held from production because labels represent spam/ham rather than targeted phishing.
