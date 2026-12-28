# Final Readiness Decision — Email Shadow Scoring

## Decision
**`SHADOW_READY_WITH_LIMITATIONS`**

## Summary
- **Production authority unchanged:** `phishing_email_logistic_v2.pkl` and all `27/27` production artifact SHA-256 checksums remain untouched.
- **Shadow scoring disabled by default:** `EMAIL_SHADOW_SCORING_ENABLED=false`.
- **Clean benchmark verified:** actual warm direct inference `p50 = 0.5722 ms` / `p95 = 0.9542 ms`; completed end-to-end `score()` `p50 = 0.7687 ms` / `p95 = 1.7126 ms`; non-blocking API submit `p50 = 0.0125 ms` / `p95 = 0.0288 ms`; cold load `3,492.78 ms`.
- **Lifecycle verified:** repeated startup/shutdown, permit release on exception, timeout recovery, and shutdown safety all passed (`4/4`).
- **Exit code 139 explained:** proven macOS sandbox Keychain block (`SecItemCopyMatching failed -50`) on Node.js startup; passes cleanly outside the sandbox.

## Remaining Limitations (Do Not Promote Candidate)
1. CPython cannot forcibly terminate threads stuck inside native C code.
2. In-memory per-tenant observation ring buffer resets on restart.
3. Cold load takes ~`3.5 s` on first enabled request unless pre-warmed.
4. Real-world `2023–2026` paired corporate/personal email benchmark is still absent.
