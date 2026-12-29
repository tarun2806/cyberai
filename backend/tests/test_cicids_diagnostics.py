"""Regression tests for experimental CICIDS diagnostic utilities (Phase 29)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from training.network.cicids_diagnostics import (
    compute_array_stats,
    compute_score_summary,
    compute_shift_metrics,
    extract_feature_importance,
    extract_positive_proba,
    map_attack_families,
    map_binary_labels,
    normalize_label_text,
    select_threshold_validation_only,
)


class _DummyXGBBooster:
    def __init__(self, scores: dict[str, float]):
        self._scores = scores

    def get_score(self, importance_type: str = "gain") -> dict[str, float]:
        return dict(self._scores)


class _DummyXGBModel:
    def __init__(self, scores: dict[str, float]):
        self._booster = _DummyXGBBooster(scores)

    def get_booster(self) -> _DummyXGBBooster:
        return self._booster


class _DummyLGBMBooster:
    def __init__(self, vals: list[float]):
        self._vals = vals

    def feature_importance(self, importance_type: str = "gain") -> np.ndarray:
        return np.asarray(self._vals, dtype=np.float64)


class _DummyLGBMModel:
    def __init__(self, vals: list[float]):
        self.booster_ = _DummyLGBMBooster(vals)


def test_label_normalization_and_mapping():
    raw = [
        "Benign",
        "  BENIGN  ",
        "DoS Hulk",
        "DDOS attack-HOIC",
        "Infilteration",
        "Web Attack \ufffd XSS",
    ]
    assert normalize_label_text("  DDOS\xa0attack–HOIC ") == "ddos attack-hoic"
    y, counts = map_binary_labels(raw, strict=True)
    assert y.tolist() == [0, 0, 1, 1, 1, 1]
    assert counts["benign"] == 2
    assert map_attack_families(raw, strict=True) == [
        "Benign",
        "Benign",
        "DoS",
        "DDoS",
        "Infiltration",
        "WebAttack",
    ]


def test_unknown_label_rejected_in_strict_mode():
    with pytest.raises(ValueError, match="Unrecognized CICIDS label"):
        map_binary_labels(["Benign", "CompletelyUnknownAttack"], strict=True)

    with pytest.raises(ValueError, match="Unrecognized CICIDS label"):
        map_attack_families([None], strict=True)

    y, _ = map_binary_labels(["Benign", "UnknownX"], strict=False)
    assert y.tolist() == [0, -1]


def test_extract_positive_proba_respects_class_order():
    proba = np.array([[0.2, 0.8], [0.9, 0.1]])
    assert np.allclose(extract_positive_proba(proba, classes=[0, 1]), [0.8, 0.1])
    assert np.allclose(extract_positive_proba(proba, classes=[1, 0]), [0.2, 0.9])

    with pytest.raises(ValueError, match="Positive class 1 missing"):
        extract_positive_proba(proba, classes=[0, 2])

    with pytest.raises(ValueError, match="Non-finite probability"):
        extract_positive_proba(np.array([[0.5, np.nan]]), classes=[0, 1])


def test_feature_importance_mapping_xgb_and_lgbm():
    names = ["Protocol", "Flow Duration", "Init Fwd Win Bytes"]
    xgb_mdl = _DummyXGBModel({"f2": 12.5, "f0": 3.0})
    xgb_imp = extract_feature_importance(xgb_mdl, names, importance_type="gain")
    assert xgb_imp == {
        "Protocol": 3.0,
        "Flow Duration": 0.0,
        "Init Fwd Win Bytes": 12.5,
    }

    with pytest.raises(ValueError, match="out of range"):
        extract_feature_importance(_DummyXGBModel({"f9": 1.0}), names)

    lgb_mdl = _DummyLGBMModel([1.0, 4.0, 9.0])
    lgb_imp = extract_feature_importance(lgb_mdl, names, importance_type="split")
    assert lgb_imp == {"Protocol": 1.0, "Flow Duration": 4.0, "Init Fwd Win Bytes": 9.0}


def test_distribution_stats_and_shift_metrics_handle_non_finite():
    arr = np.array([0.0, 1.0, 2.0, np.nan, np.inf, -np.inf])
    stats = compute_array_stats(arr)
    assert stats["nan_count"] == 1
    assert stats["pos_inf_count"] == 1
    assert stats["neg_inf_count"] == 1
    assert stats["finite_count"] == 3
    assert stats["missing_pct"] == 50.0
    assert stats["zero_pct"] == pytest.approx(33.3333, rel=1e-3)

    ref = np.linspace(0.0, 1.0, 200)
    same = compute_shift_metrics(ref, ref)
    shifted = compute_shift_metrics(ref, ref + 5.0)
    assert same["ks"] == 0.0
    assert same["psi"] == 0.0
    assert shifted["ks"] == 1.0
    assert shifted["smd"] > 5.0


def test_score_summary_and_validation_only_threshold():
    scores = np.array([0.01, 0.04, 0.05, 0.49, 0.50, 0.99])
    summary = compute_score_summary(scores, thresholds=(0.05, 0.50))
    assert summary["count"] == 6
    assert summary["positive_rates"]["0.05"] == pytest.approx(4 / 6, abs=1e-3)
    assert summary["positive_rates"]["0.50"] == pytest.approx(2 / 6, abs=1e-3)

    y_val = np.array([0, 0, 0, 0, 1, 1])
    p_val = np.array([0.01, 0.02, 0.03, 0.20, 0.60, 0.80])
    thr = select_threshold_validation_only(y_val, p_val, target_fpr=0.0)
    assert thr >= 0.21

    with pytest.raises(ValueError, match="non-finite"):
        select_threshold_validation_only(y_val, np.array([0.1, np.nan, 0.1, 0.1, 0.9, 0.9]))
