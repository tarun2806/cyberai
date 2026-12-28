# Phishing Email Model Training & Evaluation
- **Production Model (`phishing_email_logistic_v2.pkl`, `41`-word vocab):** **`20/24` (`83.3%`)** zero vectors on realistic email benchmark. **RETAINED UNCHANGED** — no promotion performed.
- **Candidate (`enron_spam_tfidf_5000_train_only.joblib`, `5,000`-word vocab):** **`0/24` (`0.0%`)** zero vectors. Held because Enron-Spam labels spam/ham rather than targeted phishing.
- **`BLK-8-001` Status:** **`OPEN / FAIL`**.
