"""Phase 13 tests for email dataset qualification, leakage-resistant splits & benchmark harness."""
import pandas as pd
import pytest

from app.services.email_dataset_benchmark import (
    DatasetManifestEntry,
    build_leakage_resistant_splits,
    evaluate_predictions_with_subgroups,
    validate_email_dataset,
    validate_manifest_entry,
    verify_no_split_leakage,
)


def _valid_entry(**overrides) -> DatasetManifestEntry:
    base = dict(
        dataset_id="sample_email_v1",
        version="1.0",
        file_path="data/missing_placeholder.parquet",
        source_url="https://zenodo.org/records/example",
        license="CC BY 4.0",
        permitted_usage="research_and_evaluation",
        acquisition_date="2026-12-28",
        verified_date_range="2024-01-01 to 2025-12-31",
        is_modern_2023_2026=True,
        label_mapping={"ham": 0, "phishing": 1},
        label_provenance="manual_analyst_verified",
        raw_mime_available=True,
        html_available=True,
        plain_text_available=True,
        header_availability="full_headers",
        sha256="a" * 64,
        message_count=100,
        class_distribution={"0": 50, "1": 50},
        known_limitations=[],
        qualification_status="BENCHMARK_READY",
    )
    base.update(overrides)
    return DatasetManifestEntry(**base)


def test_manifest_blocks_benchmark_ready_on_unverified_metadata():
    ok, errs = validate_manifest_entry(
        _valid_entry(license="UNKNOWN", source_url=None, verified_date_range=None, label_provenance=None, sha256=None),
        verify_checksum_on_disk=False,
    )
    assert ok is False
    assert "BENCHMARK_READY_MISSING_SOURCE_URL" in errs
    assert "BENCHMARK_READY_UNVERIFIED_LICENSE" in errs
    assert "BENCHMARK_READY_MISSING_DATE_RANGE" in errs
    assert "BENCHMARK_READY_MISSING_LABEL_PROVENANCE" in errs
    assert "BENCHMARK_READY_MISSING_SHA256" in errs


def test_manifest_blocks_single_class_and_invalid_label_mapping():
    ok, errs = validate_manifest_entry(
        _valid_entry(class_distribution={"1": 100}, label_mapping={"bad": 2}),
        verify_checksum_on_disk=False,
    )
    assert ok is False
    assert "BENCHMARK_READY_SINGLE_CLASS" in errs
    assert "INVALID_LABEL_MAPPING_VALUES" in errs


def test_manifest_detects_checksum_mismatch(tmp_path):
    f = tmp_path / "ds.csv"
    f.write_text("text,label\nhello,0\n", encoding="utf-8")
    ok, errs = validate_manifest_entry(
        _valid_entry(file_path="ds.csv", sha256="0" * 64),
        repo_root=tmp_path,
        verify_checksum_on_disk=True,
    )
    assert ok is False
    assert "CHECKSUM_MISMATCH" in errs


def test_dataset_validation_privacy_safe_and_missing_auth_not_failure():
    secret = "TOP_SECRET_CREDENTIAL_BODY_999"
    df = pd.DataFrame([
        {"text": f"Hello {secret} https://example.com", "label": 0, "date": "2024-01-01T10:00:00Z", "content_types": "text/plain"},
        {"text": "Verify account https://phish.example", "label": 1, "date": "2024-01-02T10:00:00Z", "content_types": "text/html"},
        {"text": "Verify account https://phish.example", "label": 1, "date": "2024-01-03T10:00:00Z", "content_types": "text/html"},
        {"text": "", "label": 0, "date": "2024-01-04T10:00:00Z", "content_types": "text/plain"},
    ])
    report = validate_email_dataset(df)
    assert report["valid"] is True
    assert report["exact_duplicate_count"] == 1
    assert report["empty_messages"] == 1
    assert report["html_count"] == 2
    assert report["plain_count"] == 2
    assert report["auth_metadata_status"] == "MISSING_NOT_FAILURE"
    assert secret not in str(report)


def test_dataset_validation_rejects_invalid_labels_and_missing_columns():
    df_bad = pd.DataFrame([{"text": "hi", "label": 5}])
    assert validate_email_dataset(df_bad)["valid"] is False
    assert validate_email_dataset(df_bad)["invalid_labels"] == 1

    df_miss = pd.DataFrame([{"body": "hi"}])
    res = validate_email_dataset(df_miss)
    assert res["valid"] is False
    assert "MISSING_COLUMN:text" in res["errors"]


def test_leakage_resistant_chronological_split_blocks_duplicates():
    rows = []
    for i in range(10):
        rows.append({
            "text": f"Unique message number {i} alpha beta gamma delta",
            "label": i % 2,
            "date": f"2024-01-{i+1:02d}T12:00:00Z",
            "sender_domain": f"dom{i}.example",
        })
    # Inject exact duplicate appearing later in test window
    rows.append({
        "text": "Unique message number 0 alpha beta gamma delta",
        "label": 0,
        "date": "2024-01-20T12:00:00Z",
        "sender_domain": "dup.example",
    })
    df = pd.DataFrame(rows)
    splits = build_leakage_resistant_splits(df, train_frac=0.6, val_frac=0.2)
    assert splits["dropped_cross_split_leakage"] >= 1
    clean, overlaps = verify_no_split_leakage(df, splits)
    assert clean is True
    assert all(v == 0 for v in overlaps.values())


def test_split_rejects_missing_timestamps():
    df = pd.DataFrame([
        {"text": "msg a", "label": 0, "date": "2024-01-01"},
        {"text": "msg b", "label": 1, "date": None},
        {"text": "msg c", "label": 0, "date": "2024-01-03"},
    ])
    with pytest.raises(ValueError, match="MISSING_OR_INVALID_TIMESTAMPS"):
        build_leakage_resistant_splits(df)


def test_benchmark_harness_guards_empty_small_and_single_class_subgroups():
    y_true = [0, 1] * 15
    y_prob = [0.1, 0.9] * 15
    zv = [False] * 30
    zv[0] = True  # one zero-vector insufficient item
    subgroups = {
        "empty": [False] * 30,
        "tiny": [i < 5 for i in range(30)],
        "only_pos": [y == 1 for y in y_true],
        "full_mix": [True] * 30,
    }
    res = evaluate_predictions_with_subgroups(y_true, y_prob, subgroups, zero_vectors=zv, min_subgroup_size=10)
    assert res["overall"]["status"] == "OK"
    assert res["overall"]["roc_auc"] == 1.0
    assert res["overall"]["zero_vector_rate"] > 0
    assert res["subgroups"]["empty"]["status"] == "EMPTY_SUBGROUP"
    assert res["subgroups"]["tiny"]["status"] == "INSUFFICIENT_SUBGROUP_SIZE"
    assert res["subgroups"]["only_pos"]["status"] == "SINGLE_CLASS_SUBGROUP"
    assert res["subgroups"]["full_mix"]["status"] == "OK"


def test_benchmark_determinism():
    y_true = [0, 1, 0, 1, 0, 1] * 5
    y_prob = [0.2, 0.8, 0.3, 0.7, 0.1, 0.9] * 5
    r1 = evaluate_predictions_with_subgroups(y_true, y_prob, {"all": [True] * len(y_true)}, min_subgroup_size=10)
    r2 = evaluate_predictions_with_subgroups(y_true, y_prob, {"all": [True] * len(y_true)}, min_subgroup_size=10)
    assert r1 == r2
