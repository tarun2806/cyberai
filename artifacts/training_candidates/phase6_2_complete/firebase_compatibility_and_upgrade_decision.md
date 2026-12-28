# Phase 6.2 — Firebase Compatibility & Upgrade Decision

## Findings

- `frontend/lib/firebase.ts` actively imports modular `firebase/app`, `firebase/auth`, and `firebase/firestore` (lines 1–31) to manage user registration, sign-in, and `users/{uid}` profiles.
- No other file in `frontend/` imports `firebase/firestore` or `grpc`.
- The only available fix for the `@grpc/grpc-js@1.9.16` advisories is the **major** version jump `firebase@12.8.0 -> firebase@13.5.1`.

## Decision: **DEFER Firebase 13 Major Upgrade (Keep `firebase@12.8.0` for Current RC)**

- Rationale: Neither gRPC advisory is reachable in CyberAI's browser/HTTPS client usage, and jumping a major Firebase SDK version without a live Firebase Auth/Firestore test emulator introduces unnecessary regression risk.
- Follow-up: Schedule `firebase@13.x` upgrade in a dedicated task with Firebase Auth/Firestore emulator tests.
