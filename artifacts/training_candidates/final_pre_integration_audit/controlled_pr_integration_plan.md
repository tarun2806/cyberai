# Controlled PR Integration Plan (Not Executed — Awaiting Authorization)

1. Create branch `release/phase4-6-multi-tenant-integration` from `main` (`c3a83ae`).
2. Stage **only** required implementation, migrations (`006`–`008`), tests, configs, `firebase.json`, `seed_e2e_tenants.py`, and `.github/workflows/`. Exclude `frontend/playwright-report/` and `frontend/test-results/`.
3. Add `frontend/playwright-report/` and `frontend/test-results/` to `frontend/.gitignore`.
4. Commit cleanly (conventional commit groups: `feat(security)`, `feat(frontend)`, `ci`, `test`).
5. Push `release/phase4-6-multi-tenant-integration` and open PR into `main`.
6. Confirm both `postgresql-migration-check.yml` (PostgreSQL `16`) and `ci-quality-gate.yml` pass on the PR head.
7. Obtain release-owner sign-off on the 4 unreachable transitive `firebase@12.8.0` gRPC advisories.
8. Merge via squash/merge commit; delete temporary `ci/pg16-migration-check` after merge.
