# CyberAI — Phase 4.1.2 Test Report

- **Command:** `python3 -m pytest backend/tests -q --no-cov`
- **Result:** **`302 passed, 3 skipped, 0 failed, 1,128 warnings in 6.19s`**
- **New tests:** `backend/tests/test_phase412_fail_closed.py` (`14/14` passing)
- **`py_compile` & `git diff --check`:** **PASS**
- **Frontend:** Unchanged in Phase 4.1.2 (`tsc --noEmit` and `npm run build` already verified green in Phase 3.5.5).
