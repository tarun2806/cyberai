"""Regression tests for Phase 30 capture-group-aware multi-dataset helpers."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from training.network.phase30_group_pipeline import (
    CAPTURE_DAY_GROUP_MAP,
    build_feature_configs,
    compute_dataset_balanced_weights,
    count_cross_split_exact_overlaps,
    fit_and_apply_calibrator,
    verify_group_disjoint,
)


def test_group_disjoint_verification():
    verify_group_disjoint(["2017_Mon", "2017_Tue"], ["2017_Wed"], ["2017_Fri", "2018_02_20"])
    with pytest.raises(ValueError, match="leakage"):
        verify_group_disjoint(["2017_Mon", "2017_Fri"], ["2017_Wed"], ["2017_Fri"])
    with pytest.raises(ValueError, match="leakage"):
        verify_group_disjoint(["2017_Mon"], ["2017_Wed"], ["2017_Wed"])


def test_same_day_files_share_capture_group():
    assert CAPTURE_DAY_GROUP_MAP["Botnet-Friday-no-metadata.parquet"] == "2017_Fri"
    assert CAPTURE_DAY_GROUP_MAP["DDoS-Friday-no-metadata.parquet"] == "2017_Fri"
    assert CAPTURE_DAY_GROUP_MAP["Portscan-Friday-no-metadata.parquet"] == "2017_Fri"
    assert CAPTURE_DAY_GROUP_MAP["Infiltration-Thursday-no-metadata.parquet"] == "2017_Thu"
    assert CAPTURE_DAY_GROUP_MAP["WebAttacks-Thursday-no-metadata.parquet"] == "2017_Thu"


def test_feature_configs_remove_exact_groups():
    feats = [
        "Protocol",
        "Init Fwd Win Bytes",
        "Init Bwd Win Bytes",
        "Fwd IAT Min",
        "Bwd IAT Min",
        "Flow IAT Min",
        "Bwd PSH Flags",
        "Avg Packet Size",
    ]
    cfgs = build_feature_configs(feats)
    assert len(cfgs["A_full_77"]) == 8
    assert len(cfgs["B_no_init_win"]) == 6
    assert "Init Fwd Win Bytes" not in cfgs["B_no_init_win"]
    assert len(cfgs["C_no_init_win_iat_min"]) == 3
    assert len(cfgs["D_robust_no_const"]) == 2
    assert cfgs["D_robust_no_const"] == ["Protocol", "Avg Packet Size"]


def test_dataset_balanced_weights_equalize_datasets_and_classes():
    y = np.array([0, 0, 0, 1, 0, 1, 1, 1])
    ds = ["2017", "2017", "2017", "2017", "2018", "2018", "2018", "2018"]
    w = compute_dataset_balanced_weights(y, ds)
    assert w.mean() == pytest.approx(1.0)
    assert w[0:4].sum() == pytest.approx(w[4:8].sum())
    assert w[(y == 0) & (np.array(ds) == "2017")].sum() == pytest.approx(
        w[(y == 1) & (np.array(ds) == "2017")].sum()
    )


def test_calibrators_and_overlap_counter():
    rng = np.random.default_rng(7)
    y = np.array([0] * 50 + [1] * 50)
    p = np.clip(np.where(y == 0, rng.normal(0.2, 0.1, 100), rng.normal(0.8, 0.1, 100)), 0.01, 0.99)
    p_platt = fit_and_apply_calibrator(p, y, np.array([0.1, 0.5, 0.9]), method="platt")
    p_iso = fit_and_apply_calibrator(p, y, np.array([0.1, 0.5, 0.9]), method="isotonic")
    assert p_platt[0] < p_platt[1] < p_platt[2]
    assert p_iso[0] <= p_iso[1] <= p_iso[2]

    with pytest.raises(ValueError, match="both classes"):
        fit_and_apply_calibrator(np.array([0.1, 0.2]), np.array([0, 0]), np.array([0.5]))

    X_tr = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], dtype=np.float32)
    X_ev = np.array([[3.0, 4.0], [9.0, 9.0]], dtype=np.float32)
    assert count_cross_split_exact_overlaps(X_tr, X_ev) == 1
