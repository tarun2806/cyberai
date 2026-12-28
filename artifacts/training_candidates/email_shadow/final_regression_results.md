# Final Regression Results

| Check | Command | Result |
|---|---|---|
| Shadow unit tests | `pytest backend/tests/test_email_shadow_scoring.py -q --no-cov` | **16 passed** |
| Shadow lifecycle tests | `pytest backend/tests/test_email_shadow_lifecycle.py -q --no-cov` | **4 passed** (`1.51s`) |
| Full backend regression | `pytest backend/tests -q --no-cov` | **405 passed, 4 skipped, 0 failed** (`18.94s`) |
| Frontend Vitest (unsandboxed) | `cd frontend && npx vitest run` | **6 passed (6)** (`2.33s`) |
| TypeScript & Next.js build (unsandboxed) | `cd frontend && npx tsc --noEmit && npm run build` | Exit `0` (`17/17` static pages) |
| Sandbox exit-139 isolation | `npx vitest run` / `npx tsc --noEmit` (sandboxed) | `139` (`SecItemCopyMatching failed -50` — sandbox Keychain limit) |
| Diff hygiene | `git diff --check` | Exit `0` |
| Production artifact SHA-256 | `artifacts/artifacts_manifest.json` | **27/27 matched** |
