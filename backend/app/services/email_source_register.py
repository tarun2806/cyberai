"""Phase 14 email dataset source-register validator & controlled acquisition gate.

STRICT GUARANTEES:
- NEVER downloads datasets, executes archive scripts, or fetches embedded URLs.
- Enforces strict evidence gates before ACQUISITION_READY status.
- Explicitly distinguishes dataset publication_date from actual email collection_period.
- Rejects spam-only or spam/phishing-conflated labels as phishing benchmark sources.
- Rejects unverified raw MIME claims without supporting evidence.
- Detects duplicate candidate IDs and produces deterministic validation output.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Sequence, Set, Tuple

SourceVerificationStatus = Literal[
    "DISCOVERED",
    "OFFICIAL_SOURCE_CONFIRMED",
    "PROVENANCE_CONFIRMED",
    "LICENSE_CONFIRMED",
    "DATA_STRUCTURE_CONFIRMED",
    "ACCESS_APPROVED",
    "ACQUISITION_READY",
    "REJECTED",
]

VALID_SOURCE_STATUSES: Set[str] = {
    "DISCOVERED",
    "OFFICIAL_SOURCE_CONFIRMED",
    "PROVENANCE_CONFIRMED",
    "LICENSE_CONFIRMED",
    "DATA_STRUCTURE_CONFIRMED",
    "ACCESS_APPROVED",
    "ACQUISITION_READY",
    "REJECTED",
}

_UNKNOWN_MARKERS = {"", "unknown", "unverified", "none", "tbd", "n/a"}


CONTROLLED_ACQUISITION_STEPS: Tuple[str, ...] = (
    "source_approval",
    "license_and_permitted_use_verification",
    "explicit_acquisition_authorization",
    "secure_download_location",
    "original_archive_checksum",
    "archive_integrity_validation",
    "safe_extraction_no_path_traversal",
    "file_type_and_size_validation",
    "dataset_schema_inspection",
    "label_and_timestamp_validation",
    "privacy_and_sensitive_data_assessment",
    "duplicate_detection",
    "raw_mime_preservation_where_permitted",
    "dataset_qualification_manifest_update",
)


def _is_known(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, str):
        return val.strip().lower() not in _UNKNOWN_MARKERS
    return True


def _is_valid_http_url(val: Any) -> bool:
    return isinstance(val, str) and val.startswith(("http://", "https://")) and len(val) > 10


def validate_source_candidate(candidate: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate a single dataset source-register candidate deterministically."""
    errors: List[str] = []

    cid = candidate.get("candidate_id")
    if not isinstance(cid, str) or not cid.strip():
        errors.append("MISSING_CANDIDATE_ID")

    status = candidate.get("qualification_status")
    if status not in VALID_SOURCE_STATUSES:
        errors.append(f"INVALID_STATUS:{status}")

    # Evidence URLs required for anything beyond DISCOVERED
    if status in VALID_SOURCE_STATUSES - {"DISCOVERED", "REJECTED"}:
        if not _is_valid_http_url(candidate.get("source_url")):
            errors.append("MISSING_SOURCE_URL")
        if not _is_valid_http_url(candidate.get("official_docs_url")):
            errors.append("MISSING_OFFICIAL_DOCS_URL")

    # Raw MIME claim requires explicit supporting evidence
    if candidate.get("raw_mime_available") is True:
        ev = candidate.get("raw_mime_evidence")
        if not _is_known(ev):
            errors.append("RAW_MIME_CLAIM_WITHOUT_EVIDENCE")

    # Hard gates for ACQUISITION_READY
    if status == "ACQUISITION_READY":
        if not _is_valid_http_url(candidate.get("source_url")):
            errors.append("ACQ_READY_MISSING_SOURCE_URL")
        if not _is_valid_http_url(candidate.get("official_docs_url")):
            errors.append("ACQ_READY_MISSING_OFFICIAL_DOCS_URL")
        if candidate.get("provenance_verified") is not True:
            errors.append("ACQ_READY_PROVENANCE_UNVERIFIED")
        if candidate.get("license_verified") is not True or not _is_known(candidate.get("license")):
            errors.append("ACQ_READY_LICENSE_UNVERIFIED")
        if candidate.get("data_structure_confirmed") is not True:
            errors.append("ACQ_READY_DATA_STRUCTURE_UNCONFIRMED")
        if candidate.get("access_approved") is not True:
            errors.append("ACQ_READY_ACCESS_NOT_APPROVED")
        # Must document actual collection period (publication_date alone is insufficient)
        if not _is_known(candidate.get("collection_period")):
            errors.append("ACQ_READY_MISSING_COLLECTION_PERIOD")
        if candidate.get("has_modern_2023_2026_collection_evidence") is not True:
            errors.append("ACQ_READY_MISSING_MODERN_COLLECTION_EVIDENCE")
        # Reject generic spam labels as phishing-qualification datasets
        label_type = str(candidate.get("label_type") or "").lower()
        if "spam" in label_type and "phishing" not in label_type:
            errors.append("ACQ_READY_SPAM_NOT_PHISHING")
        if label_type == "spam_and_phishing_mixed":
            errors.append("ACQ_READY_SPAM_PHISHING_CONFLATED")
        if candidate.get("rejection_reasons"):
            errors.append("ACQ_READY_HAS_REJECTION_REASONS")

    return (len(errors) == 0), sorted(errors)


def validate_source_register(register: Dict[str, Any]) -> Dict[str, Any]:
    """Validate an entire dataset_source_register.json payload deterministically."""
    errors: List[str] = []
    candidates = register.get("candidates")
    if not isinstance(candidates, list):
        return {
            "valid": False,
            "errors": ["MISSING_CANDIDATES_LIST"],
            "total_candidates": 0,
            "summary": {},
            "candidate_errors": {},
        }

    seen_ids: Set[str] = set()
    dup_ids: List[str] = []
    candidate_errors: Dict[str, List[str]] = {}
    counts: Dict[str, int] = {
        "discovered": len(candidates),
        "official_source_confirmed_or_higher": 0,
        "provenance_verified": 0,
        "license_verified": 0,
        "modern_collection_documented": 0,
        "raw_mime_evidenced": 0,
        "mixed_legit_and_phishing": 0,
        "acquisition_ready": 0,
        "rejected": 0,
    }

    for cand in candidates:
        cid = str(cand.get("candidate_id") or "<missing>")
        if cid in seen_ids:
            dup_ids.append(cid)
        seen_ids.add(cid)

        ok, c_errs = validate_source_candidate(cand)
        if not ok:
            candidate_errors[cid] = c_errs

        st = cand.get("qualification_status")
        if st != "DISCOVERED" and st != "REJECTED":
            counts["official_source_confirmed_or_higher"] += 1
        if cand.get("provenance_verified") is True:
            counts["provenance_verified"] += 1
        if cand.get("license_verified") is True:
            counts["license_verified"] += 1
        if cand.get("has_modern_2023_2026_collection_evidence") is True:
            counts["modern_collection_documented"] += 1
        if cand.get("raw_mime_available") is True and _is_known(cand.get("raw_mime_evidence")):
            counts["raw_mime_evidenced"] += 1
        if cand.get("category") == "mixed":
            counts["mixed_legit_and_phishing"] += 1
        if st == "ACQUISITION_READY":
            counts["acquisition_ready"] += 1
        if st == "REJECTED":
            counts["rejected"] += 1

    if dup_ids:
        errors.append(f"DUPLICATE_CANDIDATE_IDS:{','.join(sorted(set(dup_ids)))}")

    all_valid = (len(errors) == 0) and (len(candidate_errors) == 0)
    return {
        "valid": all_valid,
        "errors": sorted(errors),
        "total_candidates": len(candidates),
        "summary": counts,
        "candidate_errors": candidate_errors,
        "required_acquisition_steps": list(CONTROLLED_ACQUISITION_STEPS),
    }
