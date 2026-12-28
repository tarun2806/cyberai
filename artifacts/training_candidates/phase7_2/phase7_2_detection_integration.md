# Phase 7.2 — Detection Module Integration

- `SourceModule` in `backend/app/core/canonical_evidence.py` extended to include `"auth"` and `"http"` alongside `"phishing"`, `"malware"`, `"network"`, `"threat_intelligence"`, `"analyst"`.
- Phase 7.1 fail-closed fixes preserved (`BLK-7-001`, `003`, `004`, `005`, `006`, `007`, `008`).
- Automatic write-through persistence inside `InferenceEngine.analyze_event()` is flagged as a clean next step (**PARTIALLY_IMPLEMENTED**).
