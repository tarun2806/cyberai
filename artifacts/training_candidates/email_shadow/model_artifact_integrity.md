# Model Artifact Integrity

## Allowlisted Candidate Artifacts
Loaded exclusively from `artifacts/training_candidates/email_phase/models/` and verified against `artifacts/training_candidates/email_phase/reports/candidate_artifact_manifest.json` **before** calling `joblib.load()`:

| Artifact | Role | SHA-256 | Size |
|---|---|---|---:|
| `email_tfidf_meajor_v1.pkl` | TF-IDF Vectorizer (`20,000` tokens) | `cdea2c3dab88ec86e366998f516d526d23ed0c2cd195add1e0bdb76373f079e5` | `782,285 B` |
| `tfidf_logreg_w12_meajor.pkl` | LogisticRegression candidate | `e98ce2ec74a1e31e49cb34090403b365e19c291d8131e1c0449d7a1164ed23a1` | `160,863 B` |

## Runtime Protections
- Untrusted paths outside `APPROVED_CANDIDATE_ROOT` are rejected (`UNTRUSTED_ARTIFACT_PATH`).
- Missing artifacts fail closed (`MISSING_CANDIDATE_ARTIFACT`).
- SHA-256 mismatches reject loading (`VECTORIZER_CHECKSUM_MISMATCH` / `MODEL_CHECKSUM_MISMATCH`).
- Interface check verifies `.transform` and `.predict_proba`.

## Production Artifact Status
All **`27/27`** production artifacts in `artifacts/artifacts_manifest.json` remain unchanged (verified SHA-256).
