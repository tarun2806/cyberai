# Phase 5 — Known Limitations and Risks

1. **Production Auth Hardening (`AuthContext.tsx`):** Pre-existing `localStorage` `'auth-bypass-token'` and hardcoded `const isAdmin = true` demo fallback must be removed and replaced with strict Firebase-only authentication before external production launch.
2. **Legacy `/api/incidents/...` routes:** Kept backward-compatible alongside `/api/tenants/{tenant_id}/...`; migrate remaining frontend pages (`incidents`, `logs`, `admin`) to `/api/tenants/...` for full UI cutover.
3. **No frontend automated test framework:** `frontend/package.json` does not include Vitest/Jest/Playwright yet.
4. **Sidebar link:** `/dashboard/workspace` is built and accessible directly; adding a navigation link in `Sidebar.tsx` is a quick follow-up.
5. **Firebase env in build:** Build printed `Firebase configuration is missing. Please check your .env.local file.` (expected in headless build without `.env.local`).
6. **`audit_logs.tenant_id` column:** Audit logs continue storing `tenant_id` in `metadata` JSON (preserving `001`–`008` immutability); dedicated indexed column recommended in migration `009`.
7. **Git state:** `main` remains at `c3a83ae`; `ci/pg16-migration-check` remains unmerged at `632d609`; Phase 4 and Phase 5 changes remain uncommitted pending release approval.
