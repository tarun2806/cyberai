"""Reusable dataset profiling helpers for CyberAI preprocessing."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def profile_dataframe(df: pd.DataFrame, numeric_only_stats: bool = True) -> Dict[str, Any]:
    """Compute missing, infinite, duplicate, constant, and dtype summary."""
    null_total = int(df.isna().sum().sum())
    dup_rows = int(df.duplicated().sum()) if len(df) <= 500_000 else None
    num_df = df.select_dtypes(include=[np.number])
    inf_total = 0
    constant_cols: List[str] = []
    for col in num_df.columns:
        arr = num_df[col].to_numpy(dtype=np.float64, copy=False)
        inf_total += int(np.isinf(arr).sum())
        finite = arr[np.isfinite(arr)]
        if finite.size == 0 or np.nanmin(finite) == np.nanmax(finite):
            constant_cols.append(col)
    profile: Dict[str, Any] = {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "null_total": null_total,
        "inf_total": inf_total,
        "duplicate_rows": dup_rows,
        "constant_numeric_columns": constant_cols,
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
    }
    if numeric_only_stats and not num_df.empty:
        profile["numeric_ranges"] = {
            c: {
                "min": float(np.nanmin(num_df[c].to_numpy(dtype=np.float64, copy=False))),
                "max": float(np.nanmax(num_df[c].to_numpy(dtype=np.float64, copy=False))),
                "mean": float(np.nanmean(num_df[c].to_numpy(dtype=np.float64, copy=False))),
            }
            for c in num_df.columns
        }
    return profile
