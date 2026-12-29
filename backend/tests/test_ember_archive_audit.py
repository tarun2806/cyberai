"""Focused unit tests for the Phase 34 streaming EMBER archive audit utility."""
from __future__ import annotations

import io
import json
import sys
import tarfile
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from training.malware.ember_archive_audit import audit_ember_archives

REPO_ROOT = BACKEND_ROOT.parent
FEAT_CONTRACT = REPO_ROOT / "data/dataset_registry/feature_contracts/malware_ember_v2_contract.json"
CLASS_MAP = REPO_ROOT / "artifacts/malware/malware_lightgbm_2026_08_class_map.json"
MODEL_META = REPO_ROOT / "artifacts/malware/malware_lightgbm_2026_08_metadata.json"


def _make_tar_bz2(path: Path, lines: list[str], member_name: str = "train_features_0.jsonl") -> None:
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    with tarfile.open(path, mode="w:bz2") as tf:
        info = tarfile.TarInfo(name=member_name)
        info.size = len(payload)
        tf.addfile(info, io.BytesIO(payload))


def _valid_record(sha: str, label: int, appeared: str = "2018-01") -> dict:
    return {
        "sha256": sha,
        "label": label,
        "appeared": appeared,
        "avclass": "",
        "histogram": [0] * 256,
        "byteentropy": [0] * 256,
        "strings": {"numstrings": 1},
        "general": {"size": 100},
        "header": {"coff": {}},
        "section": {"sections": []},
        "imports": {},
        "exports": [],
        "datadirectories": [{"name": f"d{i}", "size": 0, "virtual_address": 0} for i in range(15)],
    }


def test_audit_valid_archive_and_cross_archive_overlap(tmp_path: Path):
    a1 = tmp_path / "ember_a.tar.bz2"
    a2 = tmp_path / "ember_b.tar.bz2"
    _make_tar_bz2(a1, [
        json.dumps(_valid_record("aaa", 0, "2017-05")),
        json.dumps(_valid_record("bbb", 1, "2017-06")),
        json.dumps(_valid_record("ccc", -1, "2017-07")),
    ])
    _make_tar_bz2(a2, [
        json.dumps(_valid_record("bbb", 1, "2018-01")),
        json.dumps(_valid_record("ddd", 0, "2018-02")),
    ])
    rep = audit_ember_archives([a1, a2], FEAT_CONTRACT, CLASS_MAP, MODEL_META, max_records_per_member=10)
    assert rep["archives"][0]["readable"] is True
    assert rep["archives"][0]["label_counts"] == {"0": 1, "1": 1, "-1": 1}
    assert rep["cross_archive_sample_overlaps"] == [
        {"archive_a": "ember_a.tar.bz2", "archive_b": "ember_b.tar.bz2", "shared_sha256_in_sample": 1}
    ]
    assert rep["offline_raw_vector_inference_executed"] is False


def test_audit_detects_malformed_json_bad_dims_unknown_label_and_duplicates(tmp_path: Path):
    bad_rec = _valid_record("dup1", 9)
    bad_rec["histogram"] = [0] * 10  # dim mismatch
    bad_rec.pop("exports")  # missing group
    a = tmp_path / "bad.tar.bz2"
    _make_tar_bz2(a, [
        "{not valid json",
        json.dumps(bad_rec),
        json.dumps(_valid_record("dup1", 0)),
        json.dumps(_valid_record("dup1", 0)),
    ])
    rep = audit_ember_archives([a], FEAT_CONTRACT, CLASS_MAP, MODEL_META, max_records_per_member=10)
    codes = set(rep["archives"][0]["reason_codes"])
    for expected in (
        "INVALID_JSON_RECORD",
        "UNKNOWN_LABEL",
        "FEATURE_GROUP_DIMENSION_MISMATCH",
        "MISSING_FEATURE_GROUP",
        "DUPLICATE_SAMPLE_HASH",
    ):
        assert expected in codes


def test_audit_handles_corrupt_or_missing_archive(tmp_path: Path):
    missing = tmp_path / "does_not_exist.tar.bz2"
    corrupt = tmp_path / "corrupt.tar.bz2"
    corrupt.write_bytes(b"not a bz2 tar archive")
    rep = audit_ember_archives([missing, corrupt], FEAT_CONTRACT, CLASS_MAP, MODEL_META)
    assert rep["archives"][0]["readable"] is False
    assert "ARCHIVE_UNREADABLE" in rep["archives"][0]["reason_codes"]
    assert rep["archives"][1]["readable"] is False
    assert "ARCHIVE_UNREADABLE" in rep["archives"][1]["reason_codes"]
