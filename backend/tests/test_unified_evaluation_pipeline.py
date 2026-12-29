"""Integration tests verifying the unified evaluation contract and pipeline separation."""
from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.evaluation_contract import evaluate_predictions
from scripts.run_unified_evaluations import (
    _build_email_summary,
    _build_malware_summary,
    _build_network_summary,
    generate_unified_report,
)


def test_contract_rejects_invalid_semantics_and_positive_class():
    r_sem = evaluate_predictions(
        labels=[0, 1],
        scores=[0.1, 0.9],
        score_semantics="magic_score",
    )
    assert r_sem.status == "INSUFFICIENT_EVIDENCE"
    assert "UNSUPPORTED_SCORE_SEMANTICS" in r_sem.limitations

    r_pos = evaluate_predictions(
        labels=[0, 1],
        scores=[0.1, 0.9],
        positive_class_label=2,
    )
    assert r_pos.status == "INSUFFICIENT_EVIDENCE"
    assert "INVALID_POSITIVE_CLASS_LABEL" in r_pos.limitations


def test_malware_network_email_summaries_preserve_separation_and_fingerprints():
    mal = _build_malware_summary()
    assert mal["model_version"] == "malware_lightgbm_2026_08"
    assert mal["model_fingerprint"] is not None
    assert mal["scaler_fingerprint"] is not None
    assert mal["policy"] == "alert_only"
    assert mal["independence_status"] == "LIMITED_VALIDATION"
    assert mal["calibration_status"] == "CALIBRATION_BLOCKED"

    net = _build_network_summary()
    assert net["feature_count"] == 78
    assert net["status"] == "NOT_EVALUABLE"
    assert net["threshold"] is None
    assert net["model_fingerprint"] is not None
    assert net["scaler_fingerprint"] is not None
    assert "destination_port" in net["feature_names_ordered"]
    assert "protocol" not in net["feature_names_ordered"]

    em = _build_email_summary()
    assert em["vocabulary_size"] == 41
    assert em["shadow_scoring_enabled"] is False
    assert em["blocker_id"] == "BLK-8-001"
    assert em["blocker_status"] == "OPEN"
    assert em["regimes_kept_separate"] is True
    assert em["regime_a_matched_period_chronological"]["reported_roc_auc"] == 0.5305
    assert em["regime_b_nazario_5_cross_dataset"]["reported_roc_auc"] == 0.8255


def test_unified_report_is_deterministic_and_separates_url_thresholds():
    r1 = generate_unified_report()
    r2 = generate_unified_report()
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
    url = r1["detectors"]["phishing_url"]
    assert url["urlset_external_diagnostic_050"]["is_production_threshold"] is False
    assert url["urlset_external_diagnostic_050"]["threshold"] == 0.50
    phi = url["phiusiil_internal_test_069"]
    if phi.get("status") == "EVALUATED":
        assert phi["threshold"] == 0.69
        assert phi["model_fingerprint"] is not None
        assert phi["scaler_fingerprint"] is not None
        assert phi["dataset_fingerprint"] is not None
