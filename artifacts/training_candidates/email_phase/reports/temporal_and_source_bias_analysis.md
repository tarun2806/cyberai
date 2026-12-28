# Temporal and Source Bias Analysis

## 1. Critical Finding: Temporal Confounding

Neither `MeAJOR` nor `Nazario_5` provides balanced modern (`2023–2026`) phishing and legitimate traffic.

### MeAJOR Year-Bucket × Label Distribution
| Year Bucket | Legitimate (0) | Phishing/Spam (1) |
|---|---:|---:|
| `2000-2004` | 30,616 | 19,570 |
| `2005-2008` | 21,489 | 23,465 |
| `2009-2014` | 0 | 7 |
| `2015-2018` | 0 | 4 |
| `2019-2026` | 1 | 7 |
| `unknown_or_malformed` | 5,529 | 2,176 |

### Nazario_5 Year-Bucket × Label Distribution
| Year Bucket | Legitimate (0) | Phishing (1) |
|---|---:|---:|
| `2000-2004` | 599 | 0 |
| `2005-2008` | 600 | 0 |
| `2015-2018` | 0 | 934 |
| `2019-2026` | 0 | 623 |
| `unknown_or_malformed` | 298 | 5 |

## 2. Implications

1. **Nazario_5 random splits are severely confounded:** legitimate messages are predominantly from **2001–2008**, while phishing messages are predominantly from **2015–2022**. A classifier trained on a random split of `Nazario_5` can achieve inflated scores by learning era-specific vocabulary/formatting rather than phishing intent.
2. **MeAJOR is historical TREC data (`trec5`, `trec6`, `trec7`):** it represents ~2000–2007 spam/phishing corpora, not modern BEC, AI-generated lures, or OAuth/QR phishing.
3. **Why Regime B (MeAJOR → Nazario_5) is the most informative test here:** it prevents both source overlap and in-corpus memorization, directly exposing how historical TREC-trained models transfer to newer (`2015–2022`) phishing lures.
