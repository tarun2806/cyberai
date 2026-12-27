"""Train-only scaling and deterministic split utilities."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler, StandardScaler


def fit_and_save_scaler(
    train_df: pd.DataFrame,
    feature_cols: List[str],
    output_path: Path,
    method: str = "standard",
) -> Tuple[object, np.ndarray]:
    """Fit StandardScaler or RobustScaler strictly on training data and save via joblib."""
    X = train_df[feature_cols].to_numpy(dtype=np.float64, copy=False)
    if np.isnan(X).any() or np.isinf(X).any():
        raise ValueError("Cannot fit scaler on data containing NaN or Inf values.")
    scaler = StandardScaler() if method == "standard" else RobustScaler()
    scaler.fit(train_df[feature_cols])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, output_path)
    return scaler, scaler.transform(train_df[feature_cols])


def deterministic_group_split(
    groups: np.ndarray,
    seed: int = 42,
    ratios: Tuple[float, float, float] = (0.70, 0.15, 0.15),
) -> np.ndarray:
    uniq = sorted(set(str(g) for g in groups))
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(uniq))
    n = len(uniq)
    n_tr = int(n * ratios[0])
    n_va = int(n * ratios[1])
    mapping = {}
    for idx, pos in enumerate(perm):
        g = uniq[pos]
        if idx < n_tr:
            mapping[g] = "train"
        elif idx < n_tr + n_va:
            mapping[g] = "val"
        else:
            mapping[g] = "test"
    return np.array([mapping[str(g)] for g in groups])
