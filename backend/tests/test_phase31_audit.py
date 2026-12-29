"""Focused regression tests for Phase 31 nested calibration and group bootstrap logic."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from scripts.run_phase31_audit import _group_bootstrap_ci
from training.network.phase30_group_pipeline import verify_group_disjoint


def test_nested_calibration_disjoint_groups():
    train = ["2017_Mon", "2017_Tue", "2017_Thu"]
    cal = ["2017_Wed", "2018_02_21"]
    thr_val = ["2018_03_01"]
    ev = ["2017_Fri", "2018_02_15"]
    # Training+Cal must never overlap with Threshold-Val or Eval
    verify_group_disjoint(train + cal, thr_val, ev)


def test_group_bootstrap_ci_returns_valid_bounds():
    rng = np.random.default_rng(0)
    groups = np.repeat(["g1", "g2", "g3", "g4", "g5"], 40)
    y = np.tile([0, 1], 100)
    p = np.clip(np.where(y == 1, rng.normal(0.75, 0.15, 200), rng.normal(0.25, 0.15, 200)), 0.01, 0.99)
    ci = _group_bootstrap_ci(y, p, groups, thr=0.50, n_boot=50, seed=42)
    assert ci["n_groups"] == 5
    assert ci["n_boot_valid"] == 50
    for key in ("roc_auc", "pr_auc", "recall", "fpr", "brier"):
        assert ci[key]["p05"] <= ci[key]["mean"] <= ci[key]["p95"]
