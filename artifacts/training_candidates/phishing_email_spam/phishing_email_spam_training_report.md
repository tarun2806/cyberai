# CyberAI — `ENRON SPAM/HAM BASELINE — NOT A PHISHING DETECTOR`

- **Dataset:** `data/phishing/processed/email/enron_spam_v1_fe9.parquet` (`21,095` train / `4,520` val / `4,522` test, stratified deduplicated, `0` text-hash leaks)
- **Transformers:** Train-only `TfidfVectorizer(max_features=5000)` + `fe9` `StandardScaler` (`5,009` total features)
- **WARNING:** **NOT a targeted phishing email detector** (1999–2005 spam vs. ham corpus). Do **not** promote as phishing detection.

| Model | Fit (s) | Val F1 / AUC | Test F1 / AUC | Test FPR / FNR | Confusion Matrix `[[TN,FP],[FN,TP]]` |
|---|---:|---|---|---|---|
| `tfidf_logreg` | 0.51 | `0.9886` / `0.9988` | `0.9852` / `0.9984` | `0.0184` / `0.0101` | `[[2296, 43], [22, 2161]]` |
| **`tfidf_linear_svm_calibrated` (best baseline)** | 1.19 | `0.9904` / `0.9993` | **`0.9860` / `0.9991`** | **`0.0132` / `0.0137`** | `[[2308, 31], [30, 2153]]` |

## Production Blocker
Acquire a genuine modern phishing email dataset (e.g., Nazario / recent BEC & credential-harvesting samples) before promoting any email model to replace `phishing_email_logistic_v2.pkl`.
