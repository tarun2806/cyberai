# Training Dataset Composition

Generated: `2026-12-28T16:18:46.945222+00:00` | Seed: `42`

## 1. Source Summary

| Dataset | Role | Raw Rows | Clean Unique Rows | Labels (0=Legit, 1=Phish/Spam) |
|---|---|---:|---:|---|
| `meajor_cleaned_preprocessed.parquet.gzip` | Training / Source-Separated Benchmark | 108,685 | 102,864 | `{'0': 57635, '1': 45229}` |
| `nazario_5_candidate_v1.parquet` | Independent Cross-Dataset Eval | 3,065 | 3,059 | `{'0': 1497, '1': 1562}` |
| `Nazario.csv` | Audit Only (single-class subset) | 1,565 | 1,527 | `{'1': 1565}` |

## 2. MeAJOR Source Breakdown (After Dedup & Overlap Exclusion)

| Source | Legitimate (0) | Phishing/Spam (1) | Total |
|---|---:|---:|---:|
| `trec5` | 27,177 | 18,608 | 45,785 |
| `trec6` | 11,144 | 3,242 | 14,386 |
| `trec7` | 19,314 | 23,379 | 42,693 |

## 3. Data Cleaning Summary (MeAJOR)

- Null label rows dropped: **1**
- Null body rows dropped: **1**
- Label-conflict unique bodies dropped: **9** (69 rows)
- Intra-dataset duplicate bodies removed: **5,728**
- Cross-dataset overlap with `Nazario_5` excluded from training: **22**
- Valid parsed years (`2000–2026`): **95,159**; malformed/missing: **7,705**

## 4. Text Contract

Input text matches `PhishingAgent.decide()`: `(subject + " " + body).strip().lower()`.
No raw email bodies or sender addresses are included in this report.
