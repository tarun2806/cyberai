# Artifact Integrity — Final Audit

## Allowlisted Candidate Files
- `artifacts/training_candidates/email_phase/models/email_tfidf_meajor_v1.pkl` (`782,285 B`, SHA-256 `cdea2c3dab88ec86e366998f516d526d23ed0c2cd195add1e0bdb76373f079e5`)
- `artifacts/training_candidates/email_phase/models/tfidf_logreg_w12_meajor.pkl` (`160,863 B`, SHA-256 `e98ce2ec74a1e31e49cb34090403b365e19c291d8131e1c0449d7a1164ed23a1`)

## Controls Verified by Tests
- Path traversal / untrusted path rejected (`UNTRUSTED_ARTIFACT_PATH`).
- Symlink escape rejected before `resolve()` (`test_symlink_artifact_escape_rejected`).
- Missing artifact fails closed (`MISSING_CANDIDATE_ARTIFACT`).
- Corrupt/malformed JSON manifest fails closed (`MANIFEST_MALFORMED`).
- SHA-256 verified **before** `joblib.load()` (`VECTORIZER_CHECKSUM_MISMATCH` / `MODEL_CHECKSUM_MISMATCH`).
- No automatic downloads, no fallback to production artifacts, no user-controlled path reaches `joblib.load()`.
- All **`27/27`** production artifacts in `artifacts/artifacts_manifest.json` match their SHA-256 checksums.
