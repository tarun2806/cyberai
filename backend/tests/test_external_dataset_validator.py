"""Focused unit tests for the Phase 32 external network dataset validator."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from training.network.external_dataset_validator import validate_external_network_dataset

REPO_ROOT = BACKEND_ROOT.parent
EXT_CONTRACT = REPO_ROOT / "data/dataset_registry/network_external_validation_contract.json"
FEAT_CONTRACT = BACKEND_ROOT / "tests/fixtures/feature_contracts/network_cicids_77feat_contract.json"
FEATURES = json.loads(FEAT_CONTRACT.read_text())["features_ordered"]


def _valid_meta(**overrides):
    meta = {
        "dataset_id": "synth_ext_test",
        "dataset_version": "1.0",
        "source_url_or_citation": "https://example.test/dataset",
        "publisher": "Test Lab",
        "collection_period": "2026-01",
        "license_id": "CC-BY-4.0",
        "license_evidence_ref": "LICENSE.txt",
        "redistribution_allowed": True,
        "raw_input_format": "pcap",
        "feature_extractor_name": "CICFlowMeter",
        "feature_extractor_version": "CICFlowMeter-v4",
        "label_methodology": "controlled_lab_verified",
        "prior_exposure_status": "untouched",
    }
    meta.update(overrides)
    return meta


def _build_df(n_days: int = 5, *, reorder: bool = False, bad_label: bool = False, nan_val: bool = False, str_col: bool = False, dup: bool = False):
    rows = []
    fams = ["DoS Hulk", "DDoS", "Bot", "PortScan", "Infiltration", "FTP-Patator", "Web Attack - XSS"]
    rng = np.random.default_rng(123)
    for d in range(n_days):
        # benign + attack per day
        for lbl in ["Benign"] + fams:
            rec = {f: float(rng.uniform(1.0, 100.0)) for f in FEATURES}
            rec["Label"] = lbl
            rec["capture_group"] = f"day_{d}"
            rec["partition"] = "eval" if d == 0 else ("thr" if d == 1 else ("cal" if d == 2 else "train"))
            rows.append(rec)
    df = pd.DataFrame(rows)
    if bad_label:
        df.loc[0, "Label"] = "mystery_attack_xyz"
    if nan_val:
        df.loc[0, FEATURES[0]] = np.nan
    if str_col:
        df[FEATURES[0]] = "not_a_number"
    if dup:
        df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    if reorder:
        cols = [FEATURES[1], FEATURES[0]] + FEATURES[2:] + ["Label", "capture_group", "partition"]
        df = df[cols]
    return df


def _write_case(tmp_path: Path, df: pd.DataFrame, meta: dict):
    dp = tmp_path / "ds.csv"
    mp = tmp_path / "meta.json"
    df.to_csv(dp, index=False)
    mp.write_text(json.dumps(meta))
    return dp, mp


def test_accepts_complete_verified_synthetic_dataset(tmp_path: Path):
    dp, mp = _write_case(tmp_path, _build_df(n_days=5), _valid_meta())
    sem = {f: "VERIFIED_EQUIVALENT" for f in FEATURES}
    res1 = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp, semantic_statuses=sem)
    res2 = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp, semantic_statuses=sem)
    assert res1 == res2  # deterministic
    assert res1["status"] == "ACCEPTED_FOR_EXTERNAL_VALIDATION"
    assert res1["reason_codes"] == []


def test_rejects_missing_provenance_license_and_bad_extractor(tmp_path: Path):
    dp, mp = _write_case(
        tmp_path,
        _build_df(n_days=5),
        _valid_meta(license_evidence_ref="", feature_extractor_version="UnknownTool-0.1", prior_exposure_status="inspected_in_prior_phases"),
    )
    res = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp)
    assert res["status"] == "REJECTED"
    for code in (
        "MISSING_PROVENANCE_FIELD",
        "MISSING_LICENSE_EVIDENCE",
        "UNSUPPORTED_EXTRACTOR_VERSION",
        "PRIOR_EXPOSURE_DISQUALIFIES_EXTERNAL_EVAL",
    ):
        assert code in res["reason_codes"]


def test_rejects_schema_order_dtype_nonfinite_and_invalid_label(tmp_path: Path):
    dp, mp = _write_case(tmp_path, _build_df(reorder=True, bad_label=True, nan_val=True), _valid_meta())
    res = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp)
    assert res["status"] == "REJECTED"
    assert "FEATURE_ORDER_MISMATCH" in res["reason_codes"]
    assert "NON_FINITE_FEATURE_VALUES" in res["reason_codes"]
    assert "INVALID_LABEL_MAPPING" in res["reason_codes"]

    dp2, mp2 = _write_case(tmp_path, _build_df(str_col=True), _valid_meta())
    res2 = validate_external_network_dataset(dp2, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp2)
    assert "FEATURE_DTYPE_INCOMPATIBLE" in res2["reason_codes"]


def test_detects_missing_feature_and_extra_feature(tmp_path: Path):
    df = _build_df(n_days=5).drop(columns=[FEATURES[-1]])
    df["extra_unexpected_col"] = 1.0
    dp, mp = _write_case(tmp_path, df, _valid_meta())
    res = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp)
    assert "FEATURE_NAME_MISMATCH_MISSING" in res["reason_codes"]
    assert "FEATURE_NAME_MISMATCH_EXTRA" in res["reason_codes"]


def test_detects_missing_capture_group_and_insufficient_coverage(tmp_path: Path):
    df_no_grp = _build_df(n_days=5).drop(columns=["capture_group"])
    dp, mp = _write_case(tmp_path, df_no_grp, _valid_meta())
    res = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp)
    assert "MISSING_CAPTURE_GROUP_METADATA" in res["reason_codes"]

    df_1day = _build_df(n_days=1)
    dp2, mp2 = _write_case(tmp_path, df_1day, _valid_meta())
    res2 = validate_external_network_dataset(dp2, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp2)
    assert res2["status"] == "PARTIALLY_VERIFIED"
    assert "INSUFFICIENT_CAPTURE_DAYS" in res2["reason_codes"]
    assert "INSUFFICIENT_FAMILY_COVERAGE" in res2["reason_codes"]
    assert "UNVERIFIED_FEATURE_SEMANTICS" in res2["reason_codes"]


def test_tracked_feature_contract_available_for_clean_checkout():
    assert FEAT_CONTRACT.is_file()
    data = json.loads(FEAT_CONTRACT.read_text(encoding="utf-8"))
    assert data["feature_count"] == 77
    assert len(data["features_ordered"]) == 77


def test_detects_duplicates_and_partition_overlap(tmp_path: Path):
    df = _build_df(n_days=5, dup=True)
    # Force same capture_group across two partitions and exact duplicate feature row
    df.loc[df.index[-1], "partition"] = "train"
    dp, mp = _write_case(tmp_path, df, _valid_meta())
    res = validate_external_network_dataset(dp, EXT_CONTRACT, FEAT_CONTRACT, metadata_path=mp)
    assert res["status"] == "REJECTED"
    assert "DUPLICATE_RECORDS" in res["reason_codes"]
    assert "PARTITION_GROUP_OVERLAP" in res["reason_codes"]
    assert "CROSS_PARTITION_EXACT_OVERLAP" in res["reason_codes"]
