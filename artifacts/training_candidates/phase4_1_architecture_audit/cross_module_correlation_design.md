# CyberAI — Phase 4.1 Cross-Module Correlation Design

*(Proposed extension over existing `backend/app/agents/correlation_agent.py` and `backend/app/core/incident_manager.py`.)*

## Practical Attack-Chain Rules
1. **Phishing email → suspicious URL → outbound network flow:** Link via normalized `eTLD+1` domain + target host/user within `15m–2h` window.
2. **Phishing attachment → malware PE detection → endpoint host:** Link via `file_sha256` + `host_id`/`user_id` within `24h` window.
3. **Suspicious domain → DNS query → network anomaly:** Link via normalized domain + `source_ip` (never shared CDN/edge IP alone!).

## False-Correlation Safeguards
- **Never correlate on timestamp proximity alone.**
- **Never treat shared IP, CDN, or cloud hosting provider as proof of a shared attack.**
- **Mandatory `tenant_id` scoping** on all correlation joins (once multi-tenancy migration lands).
- Require explicit `correlation_key`, `window_seconds`, `relationship_strength` (`weak`/`medium`/`strong`), and provenance links to original `evidence_id`s.
