# CyberAI — Phase 3.5.3 Risk Semantics Audit

## 1. `RiskEngine` Weights (`sum = 1.0`)
`network: 0.19`, `phishing: 0.25`, `malware: 0.19`, `zeroday: 0.09`, `auth: 0.13`, `http: 0.15`.

## 2. Scenario Matrix Outcomes (Verified Live)

| Scenario | `aggregate_score` | Severity | Actionable | `unavailable_signals` | `ConfidenceAgent` `agreement` | Finding |
|---|---:|---|---|---|---|---|
| **A.** All valid | `0.0910` | `INFORMATIONAL` | False | `[]` | `0.00` | PASS |
| **B.** Network invalid, others valid | `0.0611` | `INFORMATIONAL` | False | `['network','zeroday']` | `0.00` | PASS (renormalized over `0.72`) |
| **C.** Network valid, phishing `None` | `0.2013` | `LOW` | False | `['phishing']` | `0.33` | PASS |
| **D.** All unavailable (`None`) | **`None`** | **`INSUFFICIENT_EVIDENCE`** | False | All 6 | **`1.00` (DEFECT)** | Risk PASS; Confidence inflates to `1.0`! |
| **E.** Only `malware=0.8` | **`0.8000`** | `HIGH` | True | 5 signals | **`1.00` (DEFECT)** | Risk PASS; Confidence inflates to `1.0`! |
| **F.** Valid zero (`0.0` all) | **`0.0000`** | `INFORMATIONAL` | False | `[]` | `1.00` | PASS — distinguishable from `D` |
| **G.** Network invalid, `phishing=0.95` | `0.3299` | `MEDIUM` | False | `['network','zeroday']` | **`1.00` (DEFECT)** | Risk PASS; Confidence inflates to `1.0`! |

## 3. Concrete Defects Found (Read-Only — Not Patched)
1. **`backend/app/agents/confidence_agent.py:30–46` (Confidence Inflation):** Returns `agreement = 1.0` when `active_signals` is empty (Scenario D) or contains only 1 signal (Scenarios E, G).
   - *Minimal patch:* Return `agreement = 0.0` / `dominant_signal = "INSUFFICIENT_EVIDENCE"` when all inputs are `None`, and apply a coverage penalty proportional to `len(unavailable) / len(scores)`.
2. **`backend/app/agents/soc_agent.py:83–84` vs `risk_engine.py:65` (Key Mismatch — pre-existing):** `SOCAgent` emits `phishing_url_score` / `phishing_email_score`, while `RiskEngine` reads `phishing_score`, silently dropping phishing's `0.25` weight to `0.0` inside `SOCAgent`.
   - *Minimal patch:* Populate `'phishing_score'` from the available URL/email threats (excluding `None`) before calling `risk_engine.calculate_risk()`.
