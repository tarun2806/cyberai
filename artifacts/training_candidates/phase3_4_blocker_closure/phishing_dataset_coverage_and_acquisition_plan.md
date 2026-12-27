# CyberAI — Phase 3.4 Phishing Dataset Coverage & Acquisition Plan

- **Current Blocker:** `PhiUSIIL` validation contains **100.00%** scheme-present URLs (`34,699 / 34,699`), while `urlset_legacy_2013` contains **99.99%** scheme-less URLs (`94,653 / 94,665`). Even at `val_target_fpr = 0.1%`, `core8_lightgbm` hits **`ext_fpr = 0.5495`** and `fe23_no_https_*` hit **`ext_fpr = 1.0000`** on scheme-less URLs.
- **Note:** No external datasets were downloaded in Phase 3.4. Sources below are recommended candidates for separate acquisition review.

## 1. Representation Root Cause
- **`PhiUSIIL`:** Raw URLs were captured as full browser URLs (`https://...` for `100%` of legitimate records, `http://` or `https://` for phishing).
- **`urlset_legacy_2013`:** Upstream CSV strips the URI scheme (`www.example.com/path`) in `99.99%` of rows (`12` exceptions retain `://`).
- **Extractor behavior (`PhishingAgent._extract_url_features()`):** Computes `has_double_slash`, `special_count`, and `url_length` directly on the input string — so missing schemes systematically shift 3 of 8 core features.

## 2. Recommended Additional Data Sources (To Acquire Separately)
| Source | Modality | Scheme Format | Labels | Update Cadence / Notes |
|---|---|---|---|---|
| **PhishTank** | Phishing URLs | Explicit `http://` / `https://` | Verified phishing | Daily feed; API/registration required; verify ToS |
| **OpenPhish** | Phishing URLs | Explicit `http://` / `https://` | Active phishing | Community feed (free non-commercial) / commercial |
| **URLhaus (abuse.ch)** | Malware/phishing URLs | Explicit scheme | Malicious URL + threat tag | Frequent; CC0 public feed |
| **Tranco (already acquired)** | Benign domains | Scheme-less hostnames | Popularity rank (**not** guaranteed benign) | Daily snapshot; use as hard-negative pool after filtering known phishing |
| **Nazario Phishing Corpus** | Phishing emails | RFC-2822 headers + body | Genuine phishing | Historical benchmark to supplement `enron_spam_data` |

## 3. Proposed Training / Validation / Test Strategy
1. **Dual-representation training:** Explicitly record `has_explicit_scheme` as provenance metadata and train/evaluate on **both** raw scheme-present URLs and intentionally scheme-stripped copies (never silently invent `https://` as observed data).
2. **Temporal holdout:** Reserve newest capture month(s) of PhishTank/OpenPhish + Tranco snapshot as untouched external test.
3. **Domain/campaign grouping:** Group splits by registered domain (`eTLD+1`) and drop exact/trailing-slash normalized duplicates before splitting.
4. **Canonical label rule:** `0 = legitimate`, `1 = phishing` (never infer polarity from sample rows).
