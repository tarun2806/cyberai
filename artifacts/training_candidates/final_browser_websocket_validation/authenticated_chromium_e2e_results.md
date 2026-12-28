# Authenticated Chromium E2E Results

- **Executed in real Chromium `161.0.8219.4`:** **`3/3` unauthenticated/bypass tests passed** (`frontend/e2e/auth_and_tenant.spec.ts`):
  1. Unauthenticated `/dashboard` → `/login` redirect.
  2. Unauthenticated `/dashboard/workspace` → `/login` redirect.
  3. Forged `localStorage` (`auth-bypass-token`, `admin`, `admin-default`) cannot bypass `AuthGuard`.
- **Executed against live Firebase Auth Emulator (`demo-cyberai`) + FastAPI `app.main:app` (API-level, NOT browser UI):** **`13/13` real-token checks passed** (see `artifacts/training_candidates/final_e2e_closure/live_emulator_execution_log.md`).
- **Not yet executed in browser UI (honestly blocked):** The 20+ authenticated browser UI login/tenant-switch/WS scenarios require running `next dev` (since `connectAuthEmulator` is intentionally disabled in `NODE_ENV=production`) together with live Redis + Firebase Auth Emulator + seeded backend in one orchestrated Playwright fixture.
