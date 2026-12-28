# CyberAI — Phase 3.5.5 Phishing Aggregation Verification

- **Producers (`backend/app/agents/phishing_agent.py`):**
  - `url_threat` (`lines 64–65`): `float(model.predict_proba(scaled)[0][1])` (`[0.0, 1.0]`, higher = phishing; fallback `0.5` if missing).
  - `email_threat` (`lines 81–82`): `float(model.predict_proba(vect)[0][1])` (`[0.0, 1.0]`, higher = spam/phishing; fallback `0.5` if missing).
  - `PhishingAgent.act()` (`line 97`) already uses `max(url_threat, email_threat)`.
- **Contract Verdict:** **VERIFIED** — both scores share `[0.0, 1.0]` normalized probability range and direction. `SOCAgent` computes `canonical_phishing_score` strictly once (`max` of valid finite components, or explicit `phishing_score`), preserving sub-scores as metadata without double-counting in `RiskEngine`.
