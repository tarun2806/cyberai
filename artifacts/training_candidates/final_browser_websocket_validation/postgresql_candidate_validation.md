# PostgreSQL Candidate Validation

- **Remote CI evidence:** GitHub Actions run [`52247363171`](https://github.com/tarun2806/cyberai/actions/runs/52247363171) on `ci/pg16-migration-check` @ `632d609` (`PostgreSQL 16.16`, **`1 passed, 16 warnings in 1.77s`**).
- **Important distinction:** That run validated commit `632d609` (migrations `001`–`008` + `models.py`). The current local candidate has **additional** uncommitted application changes (`main.py`, `firebase_auth.py`, `api/tenant.py`, `incident_manager.py`, `incident_search.py`, `soar/service.py`, frontend) that have **not** been pushed or re-run in PostgreSQL CI.
- **Migration files (`001`–`008`) and `models.py` are unchanged since `632d609`.**
- Full candidate CI validation should be run on the PR once Git integration is authorized.
