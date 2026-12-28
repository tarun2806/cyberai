# CyberAI — Phase 4.3 Cross-Tenant Security Test Report

- **Focused Phase 4.3 suite (`backend/tests/test_phase43_multi_tenant.py`):** **`14/14` PASSED** (valid membership, unauthenticated `401`, missing/empty/inactive/revoked/cross-tenant/stranger `403`, query scoping excluding Tenant B & `NULL` legacy rows, `assert_same_tenant`, RBAC matrix, `CanonicalEvidence` binding, unique membership `IntegrityError`).
- **Full backend pytest (`python3 -m pytest backend/tests -q --no-cov`):** **`317 passed, 4 failed, 3 skipped, 1,333 warnings in 10.53s`**.
  - **All 4 failures** are in `test_phase51_mitre_mapping.py` (`sqlite3.OperationalError: no such column: incidents.tenant_id`) because that test reads the existing unmigrated on-disk SQLite dev DB (`cyberai.db`), which was intentionally **not** migrated in Phase 4.3.
- **`py_compile` & `git diff --check`:** **PASS**.
