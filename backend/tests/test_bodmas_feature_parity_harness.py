"""Focused tests for the offline BODMAS vs. CyberAI EMBER v2 parity harness."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.malware_feature_extractor import EMBER_V2_FEATURE_COUNT
from training.malware.bodmas_feature_parity_harness import compare_ember_v2_vectors


def test_awaiting_data_reports_blocked_checks_and_lief_mismatch():
    report = compare_ember_v2_vectors()
    assert report["status"] == "AWAITING_AUTHORIZED_DATA"
    assert report["parity_verified"] is False
    assert "lief_0_9_0_vs_0_15_1_behavioral_parity" in report["blocked_checks"]
    lief_cmp = report["contract_alignment"]["lief_version_comparison"]
    assert lief_cmp["bodmas_reference_lief"] == "0.9.0"
    assert lief_cmp["cyberai_worker_lief"] == "0.15.1"
    assert lief_cmp["lief_version_match"] is False
    assert report["contract_alignment"]["prod_uses_placeholder_names"] is True


def test_synthetic_matching_arrays_never_claim_real_parity():
    arr = np.zeros((2, EMBER_V2_FEATURE_COUNT), dtype=np.float32)
    report = compare_ember_v2_vectors(arr, arr, is_real_pe_data=False)
    assert report["status"] == "NON_PRODUCTION_INPUT_ONLY"
    assert report["parity_verified"] is False
    assert len(report["group_reports"]) == 9


def test_detects_dimension_mismatch_and_non_finite_values():
    bad = np.zeros((2, 100), dtype=np.float32)
    good = np.zeros((2, EMBER_V2_FEATURE_COUNT), dtype=np.float32)
    assert compare_ember_v2_vectors(bad, good, is_real_pe_data=True)["status"] == "DIMENSION_MISMATCH"

    with_nan = good.copy()
    with_nan[0, 5] = np.nan
    report_nan = compare_ember_v2_vectors(with_nan, good, is_real_pe_data=True)
    assert report_nan["status"] == "NON_FINITE_VALUES_DETECTED"
    assert report_nan["parity_verified"] is False
    assert report_nan["non_finite_values_detected"] is True
