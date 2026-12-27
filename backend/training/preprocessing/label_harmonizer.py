"""Canonical label harmonization helpers for CyberAI datasets."""
from __future__ import annotations

from typing import Dict

import pandas as pd

# Canonical binary labels across CyberAI:
#   URL phishing:  0 = legitimate, 1 = phishing
#   Email spam:    0 = ham,        1 = spam  (kept separate from phishing!)
#   Malware PE:    0 = benign,     1 = malicious (-1 = unlabeled)
#   Network flows: 0 = benign,     1 = malicious


def apply_label_mapping(series: pd.Series, mapping: Dict[Any, int], strict: bool = True) -> pd.Series:
    mapped = series.map(mapping)
    if strict and mapped.isna().any():
        bad = series[mapped.isna()].value_counts(dropna=False).to_dict()
        raise ValueError(f"Unmapped label values found: {bad}")
    return mapped.astype("Int64" if mapped.isna().any() else "int64")


def clean_cicids_attack_label(label: str) -> str:
    s = str(label).strip().replace("\ufffd", "-")
    if s == "Infilteration":
        return "Infiltration"
    return s
