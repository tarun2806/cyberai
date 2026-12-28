# Phase 9 — Email Model Training & Evaluation
- **Classification:** `FAIL` (Prod 41-word model retained unchanged pending real phishing corpus)
- **Zero-Vector Coverage Comparison (`24` realistic samples across 4 categories):**
  - Prod `phishing_email_tfidf_v2.pkl` (`41` words): **`20/24` (`83.3%`)** zero vectors (`legit_business` `75%`, `realistic_phishing` `75%`, `spam` `100%`, `ambiguous` `100%`).
  - Candidate `enron_spam_tfidf_5000_train_only.joblib` (`5,000` words): **`0/24` (`0.0%`)** zero vectors across all 4 categories.
- **Promotion Decision:** Held — Enron-Spam classifies spam/ham rather than targeted phishing.
