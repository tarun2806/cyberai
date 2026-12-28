# CyberAI — Phase 4.1.2 Phishing Fail-Closed Remediation (`BLK-4.1-003`)

- **File Updated:** `backend/app/agents/phishing_agent.py`
- **Status:** **RESOLVED & VERIFIED**
- **Changes:**
  - `observe()` normalizes URL/email strings without inventing empty defaults, flagging blank/non-string inputs explicitly.
  - `decide()` initializes `url_threat=None`, `email_threat=None`, `confidence=None`, `status="invalid_input"`.
  - Missing/empty URL+email returns `invalid_input` (`MISSING_PHISHING_INPUT`) — never `0.0/CLEAN`.
  - Valid single-channel URL-only or email-only requests remain fully supported, leaving the omitted channel as `None`.
  - Guarded `PhishingAgent.act()` to return `NO_ACTION_INVALID_INPUT` when no valid threat score exists.
