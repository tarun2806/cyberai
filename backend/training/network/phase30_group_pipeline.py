"""Experimental capture-group-aware multi-dataset helpers for Phase 30.

Strictly experimental tooling: never imported by production inference paths.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

# Predeclared capture-day grouping (prevents same-day files splitting across train/val/test).
CAPTURE_DAY_GROUP_MAP: Dict[str, str] = {
    # CICIDS-2017 (8 files -> 5 capture days)
    "Benign-Monday-no-metadata.parquet": "2017_Mon",
    "Bruteforce-Tuesday-no-metadata.parquet": "2017_Tue",
    "DoS-Wednesday-no-metadata.parquet": "2017_Wed",
    "Infiltration-Thursday-no-metadata.parquet": "2017_Thu",
    "WebAttacks-Thursday-no-metadata.parquet": "2017_Thu",
    "Botnet-Friday-no-metadata.parquet": "2017_Fri",
    "DDoS-Friday-no-metadata.parquet": "2017_Fri",
    "Portscan-Friday-no-metadata.parquet": "2017_Fri",
    # CSE-CIC-IDS2018 (10 files -> 10 capture days)
    "Bruteforce-Wednesday-14-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_14",
    "DoS1-Thursday-15-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_15",
    "DoS2-Friday-16-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_16",
    "DDoS1-Tuesday-20-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_20",
    "DDoS2-Wednesday-21-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_21",
    "Web1-Thursday-22-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_22",
    "Web2-Friday-23-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_23",
    "Infil1-Wednesday-28-02-2018_TrafficForML_CICFlowMeter.parquet": "2018_02_28",
    "Infil2-Thursday-01-03-2018_TrafficForML_CICFlowMeter.parquet": "2018_03_01",
    "Botnet-Friday-02-03-2018_TrafficForML_CICFlowMeter.parquet": "2018_03_02",
}

INIT_WIN_FEATURES = ("Init Fwd Win Bytes", "Init Bwd Win Bytes")
IAT_MIN_FEATURES = ("Fwd IAT Min", "Bwd IAT Min", "Flow IAT Min")
CONSTANT_TRAIN_2017 = (
    "Bwd PSH Flags",
    "Bwd URG Flags",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
    "Bwd Avg Bulk Rate",
)


def build_feature_configs(all_features: Sequence[str]) -> Dict[str, List[str]]:
    """Build the four predeclared Phase 30 feature configurations."""
    feats = list(all_features)
    drop_b = set(INIT_WIN_FEATURES)
    drop_c = drop_b | set(IAT_MIN_FEATURES)
    # Config D: drop Init Win + IAT Min + known constant-zero CICIDS-2017 columns (strictly prior/train-only evidence)
    drop_d = drop_c | set(CONSTANT_TRAIN_2017)
    return {
        "A_full_77": feats,
        "B_no_init_win": [f for f in feats if f not in drop_b],
        "C_no_init_win_iat_min": [f for f in feats if f not in drop_c],
        "D_robust_no_const": [f for f in feats if f not in drop_d],
    }


def verify_group_disjoint(
    train_groups: Sequence[str],
    val_groups: Sequence[str],
    test_groups: Sequence[str],
) -> None:
    """Fail closed if any capture group overlaps across train/val/test partitions."""
    tr, va, te = set(train_groups), set(val_groups), set(test_groups)
    inter_tr_va = tr & va
    inter_tr_te = tr & te
    inter_va_te = va & te
    if inter_tr_va or inter_tr_te or inter_va_te:
        raise ValueError(
            f"Capture-group leakage detected: tr∩va={sorted(inter_tr_va)}, "
            f"tr∩te={sorted(inter_tr_te)}, va∩te={sorted(inter_va_te)}"
        )


def compute_dataset_balanced_weights(
    y: np.ndarray,
    dataset_ids: Sequence[str],
) -> np.ndarray:
    """Compute sample weights balancing both dataset representation and binary classes.

    Each dataset receives equal total weight, and within each dataset benign/attack
    classes receive equal total weight (mean overall weight normalized to 1.0).
    """
    y_arr = np.asarray(y, dtype=np.int64)
    ds_arr = np.asarray(dataset_ids)
    n = y_arr.size
    if n == 0 or ds_arr.size != n:
        raise ValueError("y and dataset_ids must be non-empty and equal length")
    weights = np.ones(n, dtype=np.float64)
    unique_ds = np.unique(ds_arr)
    for ds in unique_ds:
        m_ds = ds_arr == ds
        present_cls = [c for c in (0, 1) if np.any(m_ds & (y_arr == c))]
        if not present_cls:
            continue
        ds_share = 1.0 / len(unique_ds)
        for c in present_cls:
            m_dc = m_ds & (y_arr == c)
            cnt = int(m_dc.sum())
            weights[m_dc] = (ds_share / len(present_cls)) / cnt
    weights *= n / max(weights.sum(), 1e-12)
    return weights


def fit_and_apply_calibrator(
    p_cal: np.ndarray,
    y_cal: np.ndarray,
    p_eval: np.ndarray,
    *,
    method: str = "platt",
) -> np.ndarray:
    """Fit Platt scaling or Isotonic regression strictly on calibration partition."""
    pc = np.clip(np.asarray(p_cal, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    pe = np.clip(np.asarray(p_eval, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    yc = np.asarray(y_cal, dtype=np.int64)
    if np.unique(yc).size < 2:
        raise ValueError("Calibration partition must contain both classes")
    if method == "platt":
        logit_c = np.log(pc / (1.0 - pc)).reshape(-1, 1)
        logit_e = np.log(pe / (1.0 - pe)).reshape(-1, 1)
        lr = LogisticRegression(C=1.0, solver="lbfgs")
        lr.fit(logit_c, yc)
        return lr.predict_proba(logit_e)[:, 1]
    if method == "isotonic":
        iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
        iso.fit(pc, yc)
        return iso.predict(pe)
    raise ValueError(f"Unsupported calibration method: {method}")


def count_cross_split_exact_overlaps(X_train: np.ndarray, X_eval: np.ndarray) -> int:
    """Count how many rows in X_train match an exact feature vector in X_eval."""
    eval_hashes = {row.tobytes() for row in X_eval}
    return sum(1 for row in X_train if row.tobytes() in eval_hashes)
