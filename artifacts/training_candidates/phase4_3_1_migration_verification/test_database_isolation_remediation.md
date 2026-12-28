# Phase 4.3.1 — Test Database Isolation Remediation

## Root Cause

The 4 failing tests in `backend/tests/test_phase51_mitre_mapping.py` called `SessionLocal()` directly, which connected to the unmigrated on-disk dev SQLite database (`./backend/data/cyberai.db` at revision `006_phase5_search`) and failed with `no such column: incidents.tenant_id` once Phase 4.3 added `tenant_id` to `Incident` in `backend/app/db/models.py`.

## Remediation Applied

Added `_isolated_session()` in `backend/tests/test_phase51_mitre_mapping.py`:

```python
def _isolated_session():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db.models import Base
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()
```

Replaced `db = SessionLocal()` with `db = _isolated_session()` in all 4 DB tests:
1. `test_incident_creation_stores_mitre_enrichment`
2. `test_incident_update_merges_new_techniques`
3. `test_duplicate_techniques_are_deduplicated`
4. `test_existing_incident_score_and_severity_unchanged`

## Guarantees

- No test assertions were weakened or skipped.
- Tests no longer depend on or mutate local developer SQLite databases.
- Note: Minor `ResourceWarning: unclosed database` warnings appeared under Python 3.14 GC (not failures; `engine.dispose()` in fixture cleanup would silence them in a future polish pass).

## Verification

- `python3 -m pytest backend/tests/test_phase51_mitre_mapping.py backend/tests/test_phase43_multi_tenant.py -v` → **29 passed, 0 failed**.
- `python3 -m pytest backend/tests -q --no-cov` → **321 passed, 3 skipped, 0 failed**.
