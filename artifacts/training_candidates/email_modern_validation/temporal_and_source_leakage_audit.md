# Temporal and Source Leakage Audit

## Controls Enforced
1. **Cross-dataset body deduplication:** `22` normalized-body overlaps between `MeAJOR` and `Nazario_5` were removed from `MeAJOR` before training.
2. **Source separation:** Validation threshold selection used **held-out `trec7` (`42,693` rows)** trained strictly on `trec5+trec6` (`60,171` rows), with `0` body overlap verified by assertion.
3. **Zero test-set tuning:** `Nazario_5` (`3,059` rows) was **never** used for vocabulary fitting, hyperparameter tuning, or threshold selection.
4. **Sender/domain leakage note:** `MeAJOR` contains **`27,424`** unique sender domains (not used directly as features because `PhishingAgent` ingests subject/body text only).
5. **Known confounding preserved transparently:**
   - `MeAJOR` covers `~2000–2007` TREC corpora (spam/phishing mixed context).
   - `Nazario_5` mixes `2001–2008` legitimate emails with `2015–2022` phishing emails.
   - Zero real `2023–2026` paired evaluation emails were available.
