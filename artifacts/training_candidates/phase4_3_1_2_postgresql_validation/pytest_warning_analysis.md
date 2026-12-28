# Phase 4.3.1.2 — Pytest Warning Analysis

Captured via a custom `pytest_warning_recorded` plugin across the full backend suite (`321 passed, 4 skipped, 1357 warnings in 6.67s`).

## Breakdown by Category (Exact Total = 1,357)

| Category | Count | % | Notes |
|---|---|---|---|
| Deprecation warnings | 1,329 | 97.9% | Dominated by `datetime.datetime.utcnow()` (`1,316`) |
| Pydantic warnings | 23 | 1.7% | `Field(..., env=...)` (`20`), `.dict()` (`2`), other (`1`) |
| Other warnings | 3 | 0.2% | `RuntimeWarning: coroutine 'TemporalEngine.get_sequence' was never awaited` (`2`), `FutureWarning: google.generativeai` (`1`) |
| SQLAlchemy warnings | 2 | 0.1% | `MovedIn20Warning: declarative_base()` |
| Resource warnings (recorded) | 0 | 0.0% | Unraisable GC `ResourceWarning: unclosed database` appear only during post-session Python GC |
| Test configuration warnings | 0 | 0.0% | None |

## Top Signatures

| Count | Category | Class | Summary |
|---|---|---|---|
| 1,316 | Deprecation | `DeprecationWarning` | `datetime.datetime.utcnow()` is deprecated (pre-existing across `models.py`, `incident_manager.py`, `soar/service.py`, `websocket_manager.py`) |
| 20 | Pydantic | `PydanticDeprecatedSince20` | `Field` extra kwarg `env` deprecated in Pydantic v2 (`backend/app/config/settings.py`) |
| 9 | Deprecation | `DeprecationWarning` | Third-party `pyparsing` camelCase method deprecations (`setName`, `delimitedList`, `leaveWhitespace`, `setParseAction`, `addParseAction`) |
| 4 | Deprecation | `DeprecationWarning` | FastAPI `on_event` deprecated (use `lifespan`) |
| 2 | SQLAlchemy | `MovedIn20Warning` | `declarative_base()` moved to `sqlalchemy.orm.declarative_base()` |
| 2 | Pydantic | `PydanticDeprecatedSince20` | `.dict()` deprecated in favor of `.model_dump()` |
| 2 | Other | `RuntimeWarning` | `coroutine 'TemporalEngine.get_sequence' was never awaited` |
| 1 | Other | `FutureWarning` | `google.generativeai` package support ended |

## Attribution to Phase 4.3.1.2

- **0 warnings** were introduced by Phase 4.3.1.2 (`1,357` before → `1,357` after).
- No unrelated mass refactoring was performed. Recommended future cleanup: replace `datetime.utcnow()` with a timezone-aware helper (`datetime.now(timezone.utc)`) and migrate `settings.py` off `Field(env=...)`.
