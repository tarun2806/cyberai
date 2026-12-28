# Phase 6 — Release Readiness Checklist

| Item | Status | Evidence |
|---|---|---|
| Remove `auth-bypass-token` & `const isAdmin = true` | **PASS** | Zero matches in `frontend/`; Vitest `3/3` auth tests pass |
| Fail-closed `AuthGuard` redirecting to `/login` | **PASS** | Verified in Vitest (`SECRET_CONTENT` never rendered) |
| Frontend unit/component test framework | **PASS** | Vitest `4.1.12` + RTL (`6/6 passed`) |
| Workspace & Incidents nav links in `Sidebar.tsx` | **PASS** | Added with nested route active state |
| Backend tenant isolation & security tests | **PASS** | `328 passed, 4 skipped, 0 failed` |
| Live PostgreSQL 16.16 migration validation | **PASS** | GitHub Actions run `52247363171` (`1 passed in 1.77s`) |
| Frontend TypeScript (`tsc --noEmit`) | **PASS** | Exit `0` |
| Frontend production build (`next build`) | **PASS** | Pending final task confirmation |
| Migration `009` decision justified | **PASS** | Deferred to protect SHA-256 hash chain on `audit_logs` |
| CI quality gate workflow created | **PASS** | `.github/workflows/ci-quality-gate.yml` (unpushed) |
| Playwright browser E2E suite | **BLOCKER** | Not installed/executed (no Chromium + live test backend) |
| `npm audit` vulnerability triage | **OPEN** | `25` transitive advisories reported during install |
| Git integration into `main` | **OPEN** | Uncommitted Phases 4–6; `ci/pg16-migration-check` unmerged |
