# Firebase Auth Emulator Configuration

## Files Created / Updated

- **`firebase.json`** (repo root): Configures Firebase Auth Emulator on `127.0.0.1:9099` (`singleProjectMode: true`).
- **`frontend/lib/firebase.ts`:** Connects `connectAuthEmulator(auth, url, { disableWarnings: true })` **only** when `process.env.NODE_ENV !== 'production'` AND `process.env.NEXT_PUBLIC_FIREBASE_AUTH_EMULATOR_HOST` is explicitly set — impossible to activate in production builds.
- **`backend/app/security/firebase_auth.py`:** Initializes Firebase Admin SDK with `options={"projectId": ...}` (zero service-account credentials) **only** when `FIREBASE_AUTH_EMULATOR_HOST` is set AND `settings.ENVIRONMENT.lower() != "production"`.

## Local Execution

```bash
firebase emulators:start --only auth --project demo-cyberai
```
(No production Firebase project or credentials required.)
