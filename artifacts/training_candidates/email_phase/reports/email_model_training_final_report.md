# Controlled Phishing Email Model Training — Final Report

## Final Decision

**`RESEARCH_ONLY_NEEDS_MODERN_INDEPENDENT_DATA`**

## Executive Summary

1. **Datasets verified & leakage-controlled:** `MeAJOR` (`102,864` clean unique rows after removing duplicates, `9` label-conflicting bodies, and **`22`** rows overlapping `Nazario_5`) and `nazario_5_candidate_v1.parquet` (`3,059` rows).
2. **Temporal confounding documented:** `MeAJOR` is historical (`~2000–2007` TREC corpora); `Nazario_5` pairs `2001–2008` legitimate emails with `2015–2022` phishing emails. Random `Nazario_5` splits are flagged as **TEMPORALLY CONFOUNDED**.
3. **Cross-dataset transfer (`MeAJOR` → `Nazario_5`):**
   - Production v2 (`41`-word vocab): ROC-AUC **0.8255**, F1 **0.7766**, FPR **24.25%**, FNR **21.77%**, zero-vector rate **21.94%**.
   - Best candidate (`tfidf_logreg_w12`, `20,000`-token vocab): ROC-AUC **0.9375**, F1 **0.8147**, FPR **4.61%**, FNR **28.23%**, zero-vector rate **0.00%**.
4. **Source-separated MeAJOR (`trec5+6` → `trec7`):**
   - Best candidate (`tfidf_logreg_w12`): ROC-AUC **0.9658**, F1 **0.8995**, vs production v2 ROC-AUC **0.5277**, F1 **0.3383**.
5. **Production untouched:** All email production artifacts match `artifacts/artifacts_manifest.json` SHA-256 checksums.

## Why Not Promote Immediately?

While the `20,000`-token candidates clearly outperform the `41`-word production model on historical and cross-corpus benchmarks, they are **not yet validated on modern, timestamp-matched (`2024–2026`) corporate ham and phishing emails**. Keep production promotion gated behind modern independent evaluation and shadow scoring.
