# Phase 6.2 — Remaining Dependency Security Assessment

## Current `npm audit` State

- **Total:** `4` (`0 critical, 0 moderate, 0 low, 4 high`) — reduced from `25` in Phase 6.1.
- **Exact dependency tree (`npm ls`):**
  ```
  frontend@0.1.0
  └─┬ firebase@12.8.0
    ├─┬ @firebase/firestore-compat@0.4.4
    │ └── @firebase/firestore@4.10.0 deduped
    └─┬ @firebase/firestore@4.10.0
      └── @grpc/grpc-js@1.9.16
  ```

## Advisory Dispositions

| Package | Version | Direct? | Reachable in CyberAI? | Fix | Disposition |
|---|---|---|---|---|---|
| `@grpc/grpc-js` | `1.9.16` | No | **No** — both advisories (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`) affect **gRPC servers**. CyberAI's Next.js frontend uses Firebase client Web Auth/Firestore over HTTPS/WebChannel and never runs a gRPC server. | `firebase@13.5.1` (`major=True`) | **Residual low practical risk; defer to Firebase 13 migration** |
| `@firebase/firestore` | `4.10.0` | No | Transitive propagation only | `firebase@13.5.1` (`major=True`) | Same |
| `@firebase/firestore-compat` | `0.4.4` | No | Unused compat entrypoint (app imports modular `firebase/firestore` only) | `firebase@13.5.1` (`major=True`) | Same |
| `firebase` | `12.8.0` | Yes | Uses `firebase/auth` + `firebase/firestore` (`frontend/lib/firebase.ts`) | `firebase@13.5.1` (`major=True`) | Same |

No `--force` upgrade or audit suppression was applied.
