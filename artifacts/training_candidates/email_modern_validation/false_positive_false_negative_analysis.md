# False-Positive & False-Negative Root-Cause Analysis (`tfidf_logreg_w12` @ `0.50`)

## Breakdown by Time Period (`Nazario_5`)

| Year Bucket | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|---:|
| `2000-2004` | 599 | 0 | 599 | N/A | N/A | 5.18% | 0.1043 |
| `2005-2008` | 600 | 0 | 600 | N/A | N/A | 5.50% | 0.1087 |
| `2015-2018` | 933 | 933 | 0 | 78.56% | 21.44% | N/A | 0.7028 |
| `2019-2026` | 627 | 627 | 0 | 61.56% | 38.44% | N/A | 0.5846 |
| `unknown_or_malformed` | 300 | 2 | 298 | 100.00% | 0.00% | 1.68% | 0.1033 |

## Breakdown by URL Token Presence

| Has URL Token | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|---:|
| `False` | 2,037 | 1,302 | 735 | 71.66% | 28.34% | 2.18% | 0.4504 |
| `True` | 1,022 | 260 | 762 | 72.31% | 27.69% | 6.96% | 0.2578 |

## Breakdown by Message Length (Characters)

| Length Bucket | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |
|---|---:|---:|---:|---:|---:|---:|---:|
| `0-200` | 141 | 69 | 72 | 62.32% | 37.68% | 6.94% | 0.3751 |
| `201-1000` | 1,538 | 912 | 626 | 73.03% | 26.97% | 2.72% | 0.4280 |
| `1001-5000` | 1,203 | 533 | 670 | 68.48% | 31.52% | 4.48% | 0.3327 |
| `5001+` | 177 | 48 | 129 | 97.92% | 2.08% | 13.18% | 0.3933 |

## Root Causes of the 28.23% FNR at Default `0.50`
1. **Domain & temporal shift:** `MeAJOR` reflects `2000–2007` TREC spam; `2015–2022` credential phishing uses different phrasing and SaaS templates.
2. **Conservative decision threshold:** At `0.50`, `tfidf_logreg_w12` prioritizes low FPR (`4.61%`) over recall (`71.77%`).
3. **Recommended operating-point target before promotion:** On real contemporary data, require `FPR ≤ 2%` and `FNR ≤ 10%` (alert-only triage) with human review.
