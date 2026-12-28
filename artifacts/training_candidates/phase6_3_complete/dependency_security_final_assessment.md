# Phase 6.3 — Dependency Security Final Assessment

Current `npm --prefix frontend audit` output confirms **4 high, 0 critical, 0 moderate, 0 low** vulnerabilities, all belonging to **one single transitive chain** rooted at `firebase@12.8.0`:

```
firebase@12.8.0
├─┬ @firebase/firestore-compat@0.4.4
│ └── @firebase/firestore@4.10.0 deduped
└─┬ @firebase/firestore@4.10.0
  └── @grpc/grpc-js@1.9.16
```

## Exact Advisories

- `GHSA-m9gg-hp2v-232j` (`@grpc/grpc-js <=1.13.5`, High): `getAuthContext` client-cert handling on gRPC servers.
- `GHSA-f596-whhp-79r4` (`@grpc/grpc-js <=1.13.5`, High): server handler error message transmission on gRPC servers.

## Exposure & Disposition

- CyberAI's frontend uses modular `firebase/auth` and `firebase/firestore` (`frontend/lib/firebase.ts`) over HTTPS/WebChannel — it **never** instantiates a gRPC server.
- `@firebase/firestore-compat` is not directly imported anywhere in `frontend/`.
- Fix requires breaking major upgrade `firebase@13.5.1` (`npm audit fix --force` avoided).
- **Disposition:** **Accepted residual risk** (non-reachable server-side advisories) pending scheduled `firebase@13.x` major upgrade with Auth/Firestore emulator tests.
