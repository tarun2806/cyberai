# Final Phishing Email Model Qualification

## Final Decision
**`RESEARCH_ONLY_NEEDS_MORE_DATA`**

## Evidence Summary
1. **No qualifying real-world 2023–2026 dataset available publicly:** Contemporary Zenodo validation sets (`13474745` / `23954793`) are ~95% synthetic templates; Hugging Face 2024–2025 compilations repackage pre-2009/pre-2023 historical corpora; `monkey.org/~jose/phishing/` is unreachable and phishing-only. Real modern legitimate email (`ham`) remains scarce due to GDPR/privacy restrictions.
2. **Threshold & FNR investigation (validation-only, `trec7`):**
   - At default `0.50`, `tfidf_logreg_w12` has `FNR = 28.23%` and `FPR = 4.61%` on `Nazario_5`.
   - At the `trec7`-selected high-recall threshold (`0.25`), `FNR` drops to **`14.40%`** (with `FPR = 12.42%`).
3. **Production artifacts untouched:** All `27/27` SHA-256 hashes in `artifacts/artifacts_manifest.json` match; historical `email_phase/` reports are preserved intact.
4. **Qualification verdict:** Do **not** promote to production yet. Retain `tfidf_logreg_w12` as the leading research candidate pending real, timestamped, consented `2023–2026` corporate/personal ham + phishing evaluation (or a controlled shadow deployment with human-in-the-loop review).
