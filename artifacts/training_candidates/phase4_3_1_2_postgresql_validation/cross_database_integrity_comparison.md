# Phase 4.3.1.2 — Cross-Database Integrity Comparison (SQLite vs PostgreSQL)

| Aspect | SQLite (Verified Live in Phase 4.3.1.1) | PostgreSQL (DDL-Verified; Live Pending) |
|---|---|---|
| Foreign-key enforcement default | **OFF** per connection unless `PRAGMA foreign_keys = ON` | **ON** always at server level |
| `ALTER TABLE ADD CONSTRAINT FK` | Requires `batch_alter_table` table rebuild | Native `ALTER TABLE ... ADD CONSTRAINT ...` |
| `ON DELETE RESTRICT` | Supported (`PRAGMA foreign_key_list` → `RESTRICT`) | Native (`referential_constraints.delete_rule = 'RESTRICT'`) |
| Nullable `tenant_id` | Multiple `NULL` rows allowed; bypasses FK check | Multiple `NULL` rows allowed; bypasses FK check |
| DDL transactionality | Non-transactional (`Will assume non-transactional DDL`) | Transactional DDL (failed migration rolls back cleanly) |
| Boolean `server_default='1'/'0'` (`001`, `005`) | Stored as integer `1`/`0` | Accepted as boolean literal input; `sa.true()`/`sa.false()` (`007`) is cleaner |
| `id` primary key auto-increment | `INTEGER PRIMARY KEY` | `SERIAL` (`user_tenant_memberships`, `threat_events`, etc.) |
| Index preservation on `008` | Verified 100% preserved (14, 21, 6, 10) | Native `ADD CONSTRAINT` does not drop/rebuild indexes |
| Downgrade `008 -> 007` | Verified (`batch_alter_table` drops FK, preserves rows) | Native `DROP CONSTRAINT` (transactional, preserves rows) |
| Offline `--sql` mode | Blocked by `sa.inspect(op.get_bind())` | Blocked by `sa.inspect(op.get_bind())` |

## Important Operational Note for SQLite

Application code using SQLite in dev/test must enable `PRAGMA foreign_keys = ON` on connection checkout if DB-level FK enforcement is expected in SQLite; PostgreSQL enforces all FKs unconditionally.
