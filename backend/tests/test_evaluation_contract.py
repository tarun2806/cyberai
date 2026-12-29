"""Comprehensive integrity tests for the unified CyberAI evaluation contract."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.evaluation_contract import (
    evaluate_predictions,
    fingerprint_sequence,
    sha256_file,
)


def test_missing_none_nan_inf_scores_are_not_treated_as_zero():
    for bad_scores in ([0.2, None], [0.2, math.nan], [0.2, math.inf], [0.2, -math.inf], [0.2, True]):
        res = evaluate_predictions(labels=[0, 1], scores=bad_scores)
        assert res.status == "INSUFFICIENT_EVIDENCE"
        assert res.roc_auc is None
        assert res.precision is None
        assert res.recall is None
        assert "MISSING_OR_NON_FINITE_SCORES" in res.limitations


def test_empty_single_class_and_invalid_label_datasets_fail_closed():
    assert evaluate_predictions(labels=[], scores=[]).status == "INSUFFICIENT_EVIDENCE"
    assert "EMPTY_DATASET" in evaluate_predictions(labels=[], scores=[]).limitations

    r_single = evaluate_predictions(labels=[0, 0, 0], scores=[0.1, 0.2, 0.3])
    assert r_single.status == "INSUFFICIENT_EVIDENCE"
    assert r_single.roc_auc is None
    assert "SINGLE_CLASS_DATASET" in r_single.limitations

    r_bad_lbl = evaluate_predictions(labels=[0, 2], scores=[0.1, 0.9])
    assert r_bad_lbl.status == "INSUFFICIENT_EVIDENCE"
    assert "INVALID_BINARY_LABELS" in r_bad_lbl.limitations

    r_len = evaluate_predictions(labels=[0, 1], scores=[0.1])
    assert r_len.status == "INSUFFICIENT_EVIDENCE"
    assert "LABEL_SCORE_LENGTH_MISMATCH" in r_len.limitations


def test_valid_evaluation_metrics_score_direction_and_probability_semantics():
    res = evaluate_predictions(
        labels=[0, 0, 1, 1],
        scores=[0.1, 0.2, 0.8, 0.9],
        detector="malware",
        model_version="malware_lightgbm_2026_08",
        dataset_id="unit_test_fixture",
        threshold=0.5,
        threshold_source="production_fixed_0.50",
        score_semantics="raw_probability_estimate",
        n_boot=50,
        seed=42,
    )
    assert res.status == "EVALUATED"
    assert res.roc_auc == 1.0
    assert res.pr_auc == 1.0
    assert res.precision == 1.0
    assert res.recall == 1.0
    assert res.false_positive_rate == 0.0
    assert res.false_negative_rate == 0.0
    assert res.brier_score is not None
    assert res.ece is not None
    assert res.threshold == 0.5
    assert res.threshold_source == "production_fixed_0.50"

    # Non-probability raw anomaly scores must NOT emit Brier/ECE
    res_anom = evaluate_predictions(
        labels=[0, 0, 1, 1],
        scores=[-0.8, -0.5, 0.2, 0.9],
        score_semantics="raw_anomaly_score",
        threshold=0.0,
        threshold_source="unit_test",
    )
    assert res_anom.status == "EVALUATED"
    assert res_anom.brier_score is None
    assert res_anom.ece is None

    # Inverted score direction (lower is more anomalous)
    res_inv = evaluate_predictions(
        labels=[0, 0, 1, 1],
        scores=[0.9, 0.8, 0.2, 0.1],
        score_semantics="raw_anomaly_score",
        threshold=0.5,
        higher_is_positive=False,
    )
    assert res_inv.roc_auc == 1.0
    assert res_inv.recall == 1.0
    assert res_inv.false_positive_rate == 0.0


def test_duplicate_detection_fingerprints_ci_determinism_and_grouping():
    r1 = evaluate_predictions(
        labels=[0, 0, 0, 1, 1, 1],
        scores=[0.1, 0.1, 0.4, 0.6, 0.8, 0.9],
        sample_ids=["a", "a", "b", "c", "d", "e"],
        groups=["bare_apex", "bare_apex", "www", "bare_apex", "www", "www"],
        threshold=0.5,
        n_boot=100,
        seed=123,
    )
    r2 = evaluate_predictions(
        labels=[0, 0, 0, 1, 1, 1],
        scores=[0.1, 0.1, 0.4, 0.6, 0.8, 0.9],
        sample_ids=["a", "a", "b", "c", "d", "e"],
        groups=["bare_apex", "bare_apex", "www", "bare_apex", "www", "www"],
        threshold=0.5,
        n_boot=100,
        seed=123,
    )
    assert r1.duplicate_count == 1
    assert any("DUPLICATE_SAMPLE_IDS_DETECTED" in x for x in r1.limitations)
    assert r1.dataset_fingerprint == r2.dataset_fingerprint
    assert r1.confidence_intervals == r2.confidence_intervals
    assert r1.group_metrics is not None
    assert set(r1.group_metrics.keys()) == {"bare_apex", "www"}
    assert json.dumps(r1.to_canonical_dict(), sort_keys=True) == json.dumps(
        r2.to_canonical_dict(), sort_keys=True
    )
    assert fingerprint_sequence(["x", "y"]) == fingerprint_sequence(["x", "y"])
    assert sha256_file(Path("/nonexistent/file/path.bin")) is None
