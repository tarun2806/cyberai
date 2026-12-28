# Authenticated Playwright Results

- **Unauthenticated & bypass browser tests (`frontend/e2e/auth_and_tenant.spec.ts`):** Executed in real Chromium `161.0.8219.4` against live Next.js `16.5.3` (`3/3 passed`).
- **Live Firebase Auth Emulator browser flow:** **NOT EXECUTED** in this session — `firebase.json`, emulator client/backend hooks, and `seed_e2e_tenants.py` are now in place and smoke-tested, but the interactive Auth Emulator + live seeded backend + Next.js dev server stack was not started together in this single run. No unexecuted scenario is marked passed.
