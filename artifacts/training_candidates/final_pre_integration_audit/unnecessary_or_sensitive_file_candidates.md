# Unnecessary or Sensitive File Candidates (Exclude from PR — Not Deleted)

| Path | Category | Action on PR |
|---|---|---|
| `frontend/playwright-report/` | Generated HTML report | **Exclude** (add to `.gitignore`) |
| `frontend/test-results/` | Generated screenshots/traces | **Exclude** (add to `.gitignore`) |
| `frontend/AGENTS.md` | Untracked agent guide | **Review before staging** |
| `artifacts/training_candidates/*/` | Audit/validation markdown reports | Stage selectively (or keep in separate docs commit) |

**No accidental `.db`, `.env`, private key, or credential files detected** (222 files scanned, 0 secret hits).
