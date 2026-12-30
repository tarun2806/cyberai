"""Integration & security tests for the isolated EMBER v2 worker boundary."""
from __future__ import annotations

import asyncio
import json
import struct
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.ember_worker_client import (
    DEFAULT_WORKER_PYTHON,
    DEFAULT_WORKER_SCRIPT,
    EmberWorkerClient,
    validate_worker_payload,
)
from app.services.malware_feature_extractor import EMBER_V2_FEATURE_COUNT, MalwareFeatureExtractionError


def _minimal_pe_stub() -> bytes:
    """Construct a minimal, safe, non-malicious MZ+PE\\x00\\x00 stub byte buffer (never executed)."""
    buf = bytearray(512)
    buf[0:2] = b"MZ"
    struct.pack_into("<I", buf, 0x3C, 0x40)
    buf[0x40:0x44] = b"PE\x00\x00"
    # COFF header (20 bytes): machine=0x014c (x86), sections=0, optional_hdr_size=0xE0
    struct.pack_into("<HHIIIHH", buf, 0x44, 0x014C, 0, 0, 0, 0, 0xE0, 0x0102)
    # Optional header magic=PE32 (0x010B)
    struct.pack_into("<H", buf, 0x58, 0x010B)
    return bytes(buf)


def test_validate_worker_payload_rejects_malformed_and_invalid_responses():
    # Malformed JSON
    with pytest.raises(MalwareFeatureExtractionError) as exc:
        validate_worker_payload(b"{bad json")
    assert exc.value.code == "INVALID_OUTPUT"

    # Error payload forwards sanitized reason_code
    with pytest.raises(MalwareFeatureExtractionError) as exc_err:
        validate_worker_payload(json.dumps({"status": "error", "reason_code": "INVALID_PE"}).encode())
    assert exc_err.value.code == "INVALID_PE"

    # Wrong feature version
    with pytest.raises(MalwareFeatureExtractionError) as exc_ver:
        validate_worker_payload(json.dumps({
            "status": "success", "feature_version": 1, "feature_count": EMBER_V2_FEATURE_COUNT,
            "features": [0.0] * EMBER_V2_FEATURE_COUNT,
        }).encode())
    assert exc_ver.value.code == "UNSUPPORTED_FEATURE_VERSION"

    # Wrong feature count / length
    with pytest.raises(MalwareFeatureExtractionError) as exc_len:
        validate_worker_payload(json.dumps({
            "status": "success", "feature_version": 2, "feature_count": 55,
            "features": [0.0] * 55,
        }).encode())
    assert exc_len.value.code == "FEATURE_CONTRACT_MISMATCH"

    # Boolean / non-numeric feature
    bad_feats = [0.0] * EMBER_V2_FEATURE_COUNT
    bad_feats[0] = True
    with pytest.raises(MalwareFeatureExtractionError) as exc_bool:
        validate_worker_payload(json.dumps({
            "status": "success", "feature_version": 2, "feature_count": EMBER_V2_FEATURE_COUNT,
            "features": bad_feats,
        }).encode())
    assert exc_bool.value.code == "INVALID_FEATURE_VALUES"

    # Valid payload passes
    ok_feats = [0.5] * EMBER_V2_FEATURE_COUNT
    out = validate_worker_payload(json.dumps({
        "status": "success", "feature_version": 2, "feature_count": EMBER_V2_FEATURE_COUNT,
        "features": ok_feats,
    }).encode())
    assert len(out) == EMBER_V2_FEATURE_COUNT
    assert out[0] == 0.5


def test_worker_client_fails_closed_when_missing_or_invalid_pe():
    missing_client = EmberWorkerClient(worker_python=REPO_ROOT / ".nonexistent_venv/bin/python")
    assert missing_client.is_available() is False
    with pytest.raises(MalwareFeatureExtractionError) as exc:
        asyncio.run(missing_client.extract_features(_minimal_pe_stub()))
    assert exc.value.code == "EXTRACTOR_UNAVAILABLE"

    with pytest.raises(MalwareFeatureExtractionError) as exc_pe:
        asyncio.run(missing_client.extract_features(b"not a pe file at all" * 10))
    assert exc_pe.value.code == "INVALID_PE"

    with pytest.raises(MalwareFeatureExtractionError) as exc_empty:
        asyncio.run(missing_client.extract_features(b""))
    assert exc_empty.value.code == "EMPTY_FILE"


@pytest.mark.skipif(not DEFAULT_WORKER_PYTHON.is_file(), reason=".venv-ember not installed")
def test_real_ember_worker_probe_and_single_string_hasher_patch():
    # 1. Genuine --probe inside isolated .venv-ember
    # Cold .venv-ember interpreter start + lief/ember/sklearn imports can
    # exceed 20s on first run (especially under AV scanning); 60s is still a
    # genuine timeout, not a hang mask.
    proc = subprocess.run(
        [str(DEFAULT_WORKER_PYTHON), str(DEFAULT_WORKER_SCRIPT), "--probe"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["status"] == "success"
    assert payload["feature_version"] == 2
    assert payload["feature_count"] == EMBER_V2_FEATURE_COUNT
    assert payload["extractor_version"] == "ember-0.1.0"

    # 2. Regression test for sklearn >= 1.2 single-string FeatureHasher patch in worker
    code = (
        "import json, sys; sys.path.insert(0, 'backend/training/malware'); "
        "import ember.features as ef, ember_worker as ew; "
        "ew._apply_sklearn_compat_patch(ef); "
        "ext = ef.PEFeatureExtractor(feature_version=2, print_feature_warning=False); "
        "raw = {'sections': [{'name': '.text', 'size': 512, 'entropy': 5.1, 'vsize': 512, 'props': ['MEM_READ', 'MEM_EXECUTE']}], 'entry': '.text'}; "
        "sec = ef.SectionInfo().process_raw_features(raw); "
        "print(json.dumps({'dim': int(sec.shape[0]), 'finite': bool((sec == sec).all())}))"
    )
    proc2 = subprocess.run(
        [str(DEFAULT_WORKER_PYTHON), "-c", code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc2.returncode == 0, proc2.stderr
    res2 = json.loads(proc2.stdout)
    assert res2 == {"dim": 255, "finite": True}


@pytest.mark.skipif(not DEFAULT_WORKER_PYTHON.is_file(), reason=".venv-ember not installed")
def test_real_ember_worker_end_to_end_extraction_or_sanitized_reject():
    """Run real EmberWorkerClient against the isolated .venv-ember interpreter with a minimal PE stub."""
    client = EmberWorkerClient()
    assert client.is_available() is True
    try:
        vec = asyncio.run(client.extract_features(_minimal_pe_stub(), timeout_seconds=90.0))
        assert len(vec) == EMBER_V2_FEATURE_COUNT
        assert all(isinstance(v, float) for v in vec)
    except MalwareFeatureExtractionError as exc:
        # Even if LIEF rejects a minimal zeroed PE stub, error MUST be sanitized & fail-closed
        assert exc.code in ("EXTRACTION_FAILED", "INVALID_PE", "INVALID_OUTPUT")
        assert "/" not in str(exc)


def test_real_benign_pe_t64_end_to_end_and_overflow_guard(tmp_path: Path):
    """Exercise genuine t64.exe PE extraction (when present) and streaming 5 MiB stdout cap."""
    # 1. Streaming 5 MiB stdout overflow test (kills worker immediately, returns INVALID_OUTPUT)
    noisy_script = tmp_path / "noisy_worker.py"
    noisy_script.write_text("import sys; sys.stdout.buffer.write(b'x' * (6 * 1024 * 1024)); sys.stdout.flush()\n")
    noisy_client = EmberWorkerClient(worker_python=Path(sys.executable), worker_script=noisy_script)
    with pytest.raises(MalwareFeatureExtractionError) as exc_ov:
        asyncio.run(noisy_client.extract_features(_minimal_pe_stub(), timeout_seconds=10.0))
    assert exc_ov.value.code == "INVALID_OUTPUT"

    # 2. Genuine pip/_vendor/distlib/t64.exe extraction (PSF/BSD Windows x86-64 launcher, never executed)
    import pip._vendor.distlib as _distlib
    t64 = Path(_distlib.__file__).resolve().parent / "t64.exe"
    if DEFAULT_WORKER_PYTHON.is_file() and t64.is_file():
        vec = asyncio.run(EmberWorkerClient().extract_features(t64.read_bytes(), timeout_seconds=90.0))
        assert len(vec) == EMBER_V2_FEATURE_COUNT
        assert sum(1 for v in vec if v != 0.0) > 100
