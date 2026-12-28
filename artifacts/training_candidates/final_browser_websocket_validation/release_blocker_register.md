# Release Blocker Register

| ID | Blocker / Risk | Status | Disposition |
|---|---|---|---|
| RB-01 | 20+ authenticated browser UI Playwright scenarios (against `next dev` + Redis + Firebase Auth Emulator + seeded backend) | **OPEN** | Real API/emulator auth (`13/13`), WS tenant endpoint test (`1/1`), and unauth/bypass Chromium tests (`3/3`) pass; full combined browser UI flow remains unexecuted. |
| RB-02 | PostgreSQL CI re-run on complete uncommitted candidate (current run `52247363171` covers `632d609`) | **OPEN (CI gate)** | Migrations `001`–`008` and `models.py` are unchanged; re-run on PR upon integration. |
| RB-03 | 4 transitive HIGH npm advisories (`firebase@12.8.0` → `@grpc/grpc-js@1.9.16`) | **ACCEPTED RESIDUAL RISK** | Server-side gRPC advisories unreachable in browser HTTPS usage; release-owner sign-off required; `firebase@13.x` scheduled post-RC. |
| RB-04 | `main` branch integration | **PENDING APPROVAL** | Uncommitted Phases 4–6.x; `ci/pg16-migration-check` unmerged at `632d609`. |
