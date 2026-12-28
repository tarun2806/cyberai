# Phase 6 — Performance and Reliability Report

- **Backend regression suite:** `328 passed, 4 skipped, 1422 warnings in 8.26s`.
- **Warning classification (consistent with Phase 4.3.1.2 detailed capture):**
  - Dominated by pre-existing `datetime.datetime.utcnow()` deprecations (`~1,316+`), Pydantic v2 `Field(..., env=...)` deprecations (`20`), third-party `pyparsing` deprecations (`9`), FastAPI `on_event` deprecations (`4`), SQLAlchemy `MovedIn20Warning` (`2`), `RuntimeWarning` unawaited coroutine (`2`), and `FutureWarning` `google.generativeai` (`1`).
  - Zero security regressions or new resource leaks introduced by Phase 6.
- **API & WebSocket reliability:** Centralized `15s` `AbortController` timeout, bounded WebSocket deduplication (`200`), exponential backoff (`3s -> 30s`), and immediate tenant-epoch teardown/purge.
- **Audit query safety:** `GET /api/tenants/{tenant_id}/audit` bounds the scan window (`min(max(limit * 4, 50), 400)`) and redacts secrets before serialization.
