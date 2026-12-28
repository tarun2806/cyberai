# Authentication Backend Verification

- `backend/app/security/firebase_auth.py`: verified token verification (`verify_firebase_token` with `check_revoked=True`), explicit `401` on expired/revoked/invalid tokens, safe `503` when unconfigured, and test-only `FIREBASE_AUTH_EMULATOR_HOST` support guarded by `settings.ENVIRONMENT.lower() != "production"`.
- Zero `auth-bypass-token`, `admin-default`, or `isAdmin = true` strings exist across `frontend/` or `backend/app/`.
