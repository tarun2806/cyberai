# CyberAI — Phase 4.3 RBAC & Authorization Report

| Tenant Role | `view_incidents` | `create_incidents` | `update_incidents` | `view_evidence` | `export_reports` | `manage_members` | `change_settings` |
|---|---|---|---|---|---|---|---|
| `owner` | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| `admin` | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| `analyst` | Yes | Yes | Yes | Yes | Yes | No | No |
| `viewer` *(default)* | Yes | No | No | Yes | No | No | No |

- Default role is `viewer` (never `admin`). Existing global `backend/app/security/rbac.py` remains untouched and backward-compatible.
