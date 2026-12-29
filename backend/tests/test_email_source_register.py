"""Phase 14 tests for email dataset source register & acquisition-readiness gates."""
import json
from pathlib import Path

from app.services.email_source_register import (
    CONTROLLED_ACQUISITION_STEPS,
    validate_source_candidate,
    validate_source_register,
)


def _acq_ready_candidate(**overrides) -> dict:
    base = {
        "candidate_id": "approved_modern_corpus",
        "source_url": "https://example.org/corpus",
        "official_docs_url": "https://example.org/corpus/docs",
        "publication_date": "2025-06-01",
        "collection_period": "2024-01 to 2025-05",
        "has_modern_2023_2026_collection_evidence": True,
        "label_type": "phishing_vs_legitimate",
        "raw_mime_available": True,
        "raw_mime_evidence": "VERIFIED_EML_SCHEMA_SPEC",
        "license": "CC BY 4.0",
        "license_verified": True,
        "provenance_verified": True,
        "data_structure_confirmed": True,
        "access_approved": True,
        "rejection_reasons": [],
        "qualification_status": "ACQUISITION_READY",
    }
    base.update(overrides)
    return base


def test_real_source_register_file_is_valid_and_zero_acq_ready():
    repo_root = Path(__file__).resolve().parents[2]
    reg_path = repo_root / "artifacts" / "training_candidates" / "email_phase" / "dataset_source_register.json"
    data = json.loads(reg_path.read_text(encoding="utf-8"))
    report = validate_source_register(data)
    assert report["valid"] is True
    assert report["errors"] == []
    assert report["candidate_errors"] == {}
    assert report["summary"]["acquisition_ready"] == 0
    assert data["downloads_performed"] is False


def test_missing_evidence_urls_rejected_beyond_discovered():
    cand = _acq_ready_candidate(
        qualification_status="OFFICIAL_SOURCE_CONFIRMED",
        source_url=None,
        official_docs_url="UNKNOWN",
    )
    ok, errs = validate_source_candidate(cand)
    assert ok is False
    assert "MISSING_SOURCE_URL" in errs
    assert "MISSING_OFFICIAL_DOCS_URL" in errs


def test_invalid_status_and_raw_mime_without_evidence_rejected():
    cand = _acq_ready_candidate(qualification_status="MAYBE_OK", raw_mime_evidence="UNKNOWN")
    ok, errs = validate_source_candidate(cand)
    assert ok is False
    assert "INVALID_STATUS:MAYBE_OK" in errs
    assert "RAW_MIME_CLAIM_WITHOUT_EVIDENCE" in errs


def test_publication_date_does_not_substitute_for_collection_period():
    cand = _acq_ready_candidate(
        publication_date="2025-10-01",
        collection_period="UNKNOWN",
        has_modern_2023_2026_collection_evidence=False,
    )
    ok, errs = validate_source_candidate(cand)
    assert ok is False
    assert "ACQ_READY_MISSING_COLLECTION_PERIOD" in errs
    assert "ACQ_READY_MISSING_MODERN_COLLECTION_EVIDENCE" in errs


def test_unverified_license_provenance_and_access_block_acquisition_ready():
    cand = _acq_ready_candidate(
        license_verified=False,
        provenance_verified=False,
        data_structure_confirmed=False,
        access_approved=False,
    )
    ok, errs = validate_source_candidate(cand)
    assert ok is False
    assert "ACQ_READY_LICENSE_UNVERIFIED" in errs
    assert "ACQ_READY_PROVENANCE_UNVERIFIED" in errs
    assert "ACQ_READY_DATA_STRUCTURE_UNCONFIRMED" in errs
    assert "ACQ_READY_ACCESS_NOT_APPROVED" in errs


def test_spam_labels_cannot_pass_as_phishing_acquisition_ready():
    ok_spam, errs_spam = validate_source_candidate(_acq_ready_candidate(label_type="spam_vs_ham"))
    assert ok_spam is False
    assert "ACQ_READY_SPAM_NOT_PHISHING" in errs_spam

    ok_mix, errs_mix = validate_source_candidate(_acq_ready_candidate(label_type="spam_and_phishing_mixed"))
    assert ok_mix is False
    assert "ACQ_READY_SPAM_PHISHING_CONFLATED" in errs_mix


def test_duplicate_candidate_ids_detected_and_output_deterministic():
    reg = {"candidates": [_acq_ready_candidate(candidate_id="dup_id"), _acq_ready_candidate(candidate_id="dup_id")]}
    r1 = validate_source_register(reg)
    r2 = validate_source_register(reg)
    assert r1 == r2
    assert r1["valid"] is False
    assert "DUPLICATE_CANDIDATE_IDS:dup_id" in r1["errors"]
    assert len(CONTROLLED_ACQUISITION_STEPS) == 14
