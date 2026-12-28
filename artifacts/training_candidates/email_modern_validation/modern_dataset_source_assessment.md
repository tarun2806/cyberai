# Modern Dataset Source Assessment (2023–2026)

## Search Objective
Identify publicly accessible, properly licensed, timestamped **real-world** email corpora containing **both legitimate (`ham`) and phishing** emails collected in **2023–2026** (target: ≥ 1,000 per class).

## Sources Investigated

| Source | Publisher / Host | Claimed / Published Date | Actual Email Collection Dates | Classes | Real vs Synthetic | Verdict |
|---|---|---|---|---|---|---|
| Phishing Validation Emails (`DOI: 10.5281/zenodo.13474745` / `23954793`) | Miltchev, Rangelov & Genchev (Zenodo / UTwente) | 2024–2026 | N/A (~95% template-generated; ~100 real stripped inbox/SMS snippets) | 1,000 safe / 1,000 phishing | **~95% synthetic** | **REJECTED** (fails real-world requirement) |
| Nazario Phishing Corpus (`monkey.org/~jose/phishing/`) | Jose Nazario | Ongoing (refs to 2023–2025) | Historical + recent phishing | Phishing only (no matched ham) | Real | **UNAVAILABLE / SINGLE-CLASS** (`monkey.org` port 443 refused in this env; no legitimate counterpart) |
| `puyang2025/seven-phishing-email-datasets` | Hugging Face | 2025 | Predominantly pre-2009 (Enron, SpamAssassin, CEAS-08, Ling, TREC) | ~203k ham/spam/phish | Real (historical) | **REJECTED** (publication date ≠ collection date; mixes spam with phishing) |
| `zefang-liu/phishing-email-dataset` | Hugging Face | 2024 | Historical Kaggle repack | ~18.7k | Real (historical) | **REJECTED** (no verified 2023–2026 timestamps) |
| `it4lia/PhishingEmailCuratedDatasets_Cleaned` | Hugging Face (Champa et al. derivative) | 2024–2025 | 1995–2022 (11 legacy corpora incl. Nazario) | Multi-source | Real (historical) | **ALREADY COVERED** (`MeAJOR` + `Nazario_5`) |
| LLM/Synthetic 2025–2026 arXiv & Kaggle datasets | Various | 2025–2026 | N/A (synthetic / LLM-generated to bypass GDPR) | Balanced | **Synthetic** | **REJECTED** (cannot substitute for real contemporary validation) |

## Key Finding
**No publicly accessible, properly licensed, timestamped real-world dataset with ≥ 1,000 legitimate emails AND ≥ 1,000 phishing emails collected in 2023–2026 could be acquired.** Real modern legitimate corporate/personal emails (`ham`) are almost entirely unavailable publicly due to **GDPR, CCPA, and corporate confidentiality**.
