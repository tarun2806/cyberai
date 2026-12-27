# Phase 3C Simulator Consolidation Report

**Scope:** Move all telemetry simulators under root `stream/`, remove `backend/app/realtime/`. No Phase 3D work, no schema changes, no ML `v2` renames.

## Moved Files

| Old Path | New Path | Target API |
|----------|----------|------------|
| `stream/event_simulator.py` | *(unchanged)* | `POST /api/agent/ask` |
| `backend/app/realtime/simulate_threats.py` | `stream/simulate_threats.py` | `POST /api/analyze` |
| `backend/app/realtime/ctu13_streamer.py` | `stream/ctu13_streamer.py` | `POST /api/analyze` |

## Removed

| Path | Reason |
|------|--------|
| `backend/app/realtime/` | Duplicate location; all simulators now live in `stream/` |

**No Python imports referenced `app.realtime`** — these are standalone CLI scripts, not FastAPI modules.

---

## Path Fix (ctu13_streamer only)

`PROJECT_ROOT` calculation updated for the new location:

```python
# Before (backend/app/realtime/ — resolved to backend/, not repo root)
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))

# After (stream/ — resolves to repo root)
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
```

CTU-13 data path unchanged: `{PROJECT_ROOT}/Data/Realtime/CTU 13/*.parquet`

---

## Final `stream/` Layout

```
stream/
├── event_simulator.py    # Random phishing/network/malware vectors
├── simulate_threats.py   # Labeled dashboard scenario replay
└── ctu13_streamer.py     # CTU-13 parquet live replay
```

### How to run

```bash
# Autonomous multi-vector simulation
python stream/event_simulator.py

# Dashboard scenario replay (normal, DDoS, phishing, etc.)
python stream/simulate_threats.py

# CTU-13 dataset streaming (requires parquet files)
python stream/ctu13_streamer.py
```

Backend must be running on `http://localhost:8000`.

---

## Documentation Updates

| File | Change |
|------|--------|
| `API_CONSOLIDATION_REPORT.md` | Updated project tree: removed `realtime/`, expanded `stream/` listing |
| `CLEANUP_REPORT.md` | Removed `realtime/` from backend tree; annotated `stream/` contents |

---

## Unchanged (intentionally)

| Item | Notes |
|------|-------|
| Simulator API endpoints | `event_simulator` → `/api/agent/ask`; others → `/api/analyze` |
| Simulator payload logic | No behavior changes beyond `PROJECT_ROOT` fix |
| ML `v2` artifact names | Untouched |
| Pydantic schemas | Phase 3D |
| Hash-chain extraction | Deferred (optional) |

---

## Validation

| Check | Result |
|-------|--------|
| `python3 -m compileall stream` | **PASS** (3 files) |
| `backend/app/realtime/` removed | **PASS** |
| Stale `app.realtime` / `backend/app/realtime` imports | **PASS** — zero references |
| Backend `compileall` | **PASS** (no backend code changed) |
