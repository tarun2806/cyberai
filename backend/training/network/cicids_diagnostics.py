"""Experimental diagnostic utilities for CICIDS-2017 / CSE-CIC-IDS2018 cross-dataset analysis.

Strictly experimental tooling: never imported by production inference paths.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)

# Canonical known label sets (lowercased, stripped, whitespace-collapsed).
KNOWN_BENIGN_LABELS = frozenset({"benign"})

# Documented attack labels across CICIDS-2017 and CSE-CIC-IDS2018 (exact normalized forms).
KNOWN_ATTACK_FAMILY_MAP: Dict[str, str] = {
    # CICIDS-2017
    "ftp-patator": "BruteForce",
    "ssh-patator": "BruteForce",
    "dos slowloris": "DoS",
    "dos slowhttptest": "DoS",
    "dos hulk": "DoS",
    "dos goldeneye": "DoS",
    "heartbleed": "DoS",
    "web attack \ufffd brute force": "WebAttack",
    "web attack \ufffd xss": "WebAttack",
    "web attack \ufffd sql injection": "WebAttack",
    "web attack - brute force": "WebAttack",
    "web attack - xss": "WebAttack",
    "web attack - sql injection": "WebAttack",
    "web attack brute force": "WebAttack",
    "web attack xss": "WebAttack",
    "web attack sql injection": "WebAttack",
    "infiltration": "Infiltration",
    "bot": "Botnet",
    "portscan": "PortScan",
    "ddos": "DDoS",
    # CSE-CIC-IDS2018
    "ftp-bruteforce": "BruteForce",
    "ssh-bruteforce": "BruteForce",
    "dos attacks-goldeneye": "DoS",
    "dos attacks-slowloris": "DoS",
    "dos attacks-slowhttptest": "DoS",
    "dos attacks-hulk": "DoS",
    "ddos attacks-loic-http": "DDoS",
    "ddos attack-loic-udp": "DDoS",
    "ddos attack-hoic": "DDoS",
    "brute force -web": "WebAttack",
    "brute force -xss": "WebAttack",
    "sql injection": "WebAttack",
    "infilteration": "Infiltration",
}


def normalize_label_text(raw: Any) -> str:
    """Normalize a raw CICIDS label string without silently masking missing values."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return ""
    # Replace non-breaking spaces / replacement chars consistently while keeping visible markers.
    text = str(raw).replace("\xa0", " ").replace("–", "-").replace("—", "-")
    return " ".join(text.strip().lower().split())


def map_binary_labels(
    raw_labels: Sequence[Any],
    *,
    strict: bool = True,
) -> Tuple[np.ndarray, Dict[str, int]]:
    """Map raw CICIDS labels to binary {0: benign, 1: malicious}.

    When strict=True (default), raises ValueError on empty or unrecognized labels
    instead of silently mapping them to 0 or 1.
    """
    y = np.empty(len(raw_labels), dtype=np.int64)
    counts: Dict[str, int] = {}
    unknown: Dict[str, int] = {}
    for i, raw in enumerate(raw_labels):
        norm = normalize_label_text(raw)
        counts[norm] = counts.get(norm, 0) + 1
        if norm in KNOWN_BENIGN_LABELS:
            y[i] = 0
        elif norm in KNOWN_ATTACK_FAMILY_MAP:
            y[i] = 1
        else:
            unknown[norm] = unknown.get(norm, 0) + 1
            y[i] = -1
    if strict and unknown:
        raise ValueError(f"Unrecognized CICIDS label(s): {unknown}")
    return y, counts


def map_attack_families(raw_labels: Sequence[Any], *, strict: bool = True) -> List[str]:
    """Map raw labels to normalized attack family names or 'Benign'."""
    out: List[str] = []
    unknown: set[str] = set()
    for raw in raw_labels:
        norm = normalize_label_text(raw)
        if norm in KNOWN_BENIGN_LABELS:
            out.append("Benign")
        elif norm in KNOWN_ATTACK_FAMILY_MAP:
            out.append(KNOWN_ATTACK_FAMILY_MAP[norm])
        else:
            unknown.add(norm)
            out.append("UNKNOWN")
    if strict and unknown:
        raise ValueError(f"Unrecognized CICIDS label(s): {sorted(unknown)}")
    return out


def extract_positive_proba(proba: np.ndarray, classes: Optional[Sequence[int]] = None) -> np.ndarray:
    """Safely select the positive-class (label == 1) probability column."""
    arr = np.asarray(proba, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] < 2:
        raise ValueError(f"Expected 2D probability array with >=2 columns, got shape {arr.shape}")
    if classes is not None:
        cls_list = list(classes)
        if 1 not in cls_list:
            raise ValueError(f"Positive class 1 missing from classes_: {cls_list}")
        pos_idx = cls_list.index(1)
    else:
        pos_idx = 1
    out = arr[:, pos_idx]
    if not np.all(np.isfinite(out)):
        raise ValueError("Non-finite probability values detected in model output")
    return out


def extract_feature_importance(
    model: Any,
    feature_names: Sequence[str],
    *,
    importance_type: str = "gain",
) -> Dict[str, float]:
    """Extract feature importance mapped unambiguously to the exact ordered contract names.

    Handles both XGBoost ('f0', 'f1', ... or named keys) and LightGBM estimators.
    """
    n = len(feature_names)
    if n == 0:
        raise ValueError("feature_names must be non-empty")

    # XGBoost sklearn API / Booster
    if hasattr(model, "get_booster"):
        booster = model.get_booster()
        xgb_type = {"split": "weight", "weight": "weight", "gain": "gain"}.get(
            importance_type, importance_type
        )
        raw = booster.get_score(importance_type=xgb_type)
        mapped = {name: 0.0 for name in feature_names}
        for key, val in raw.items():
            if key in mapped:
                mapped[key] = float(val)
            elif key.startswith("f") and key[1:].isdigit():
                idx = int(key[1:])
                if 0 <= idx < n:
                    mapped[feature_names[idx]] = float(val)
                else:
                    raise ValueError(f"Booster feature index out of range: {key} for {n} features")
            else:
                raise ValueError(f"Unmapped booster feature key: {key}")
        return mapped

    # LightGBM sklearn API
    if hasattr(model, "booster_") and hasattr(model.booster_, "feature_importance"):
        lgb_type = {"weight": "split", "split": "split", "gain": "gain"}.get(
            importance_type, importance_type
        )
        vals = model.booster_.feature_importance(importance_type=lgb_type)
        if len(vals) != n:
            raise ValueError(f"Expected {n} importance entries, got {len(vals)}")
        return {name: float(v) for name, v in zip(feature_names, vals)}

    if hasattr(model, "feature_importances_"):
        vals = np.asarray(model.feature_importances_, dtype=np.float64)
        if len(vals) != n:
            raise ValueError(f"Expected {n} importance entries, got {len(vals)}")
        return {name: float(v) for name, v in zip(feature_names, vals)}

    raise TypeError(f"Unsupported estimator type for importance extraction: {type(model).__name__}")


def compute_array_stats(values: np.ndarray) -> Dict[str, Any]:
    """Compute finite distribution stats plus missing/non-finite counts for a 1D numeric array."""
    arr = np.asarray(values, dtype=np.float64)
    n = int(arr.size)
    nan_count = int(np.isnan(arr).sum())
    pos_inf = int(np.isposinf(arr).sum())
    neg_inf = int(np.isneginf(arr).sum())
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return {
            "count": n,
            "missing_pct": 100.0 if n else 0.0,
            "nan_count": nan_count,
            "pos_inf_count": pos_inf,
            "neg_inf_count": neg_inf,
            "finite_count": 0,
            "min": None,
            "max": None,
            "mean": None,
            "std": None,
            "median": None,
            "p01": None,
            "p05": None,
            "p25": None,
            "p75": None,
            "p95": None,
            "p99": None,
            "nunique": 0,
            "zero_pct": None,
        }
    q = np.percentile(finite, [1, 5, 25, 50, 75, 95, 99])
    return {
        "count": n,
        "missing_pct": round(100.0 * (nan_count + pos_inf + neg_inf) / max(n, 1), 4),
        "nan_count": nan_count,
        "pos_inf_count": pos_inf,
        "neg_inf_count": neg_inf,
        "finite_count": int(finite.size),
        "min": float(finite.min()),
        "max": float(finite.max()),
        "mean": float(finite.mean()),
        "std": float(finite.std()),
        "median": float(q[3]),
        "p01": float(q[0]),
        "p05": float(q[1]),
        "p25": float(q[2]),
        "p75": float(q[4]),
        "p95": float(q[5]),
        "p99": float(q[6]),
        "nunique": int(np.unique(finite).size),
        "zero_pct": round(100.0 * float((finite == 0.0).mean()), 4),
    }


def compute_psi(reference: np.ndarray, target: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index using reference-quantile bin edges (finite values only)."""
    ref = np.asarray(reference, dtype=np.float64)
    tgt = np.asarray(target, dtype=np.float64)
    ref = ref[np.isfinite(ref)]
    tgt = tgt[np.isfinite(tgt)]
    if ref.size == 0 or tgt.size == 0:
        return float("nan")
    edges = np.unique(np.percentile(ref, np.linspace(0, 100, bins + 1)))
    if edges.size < 2:
        return 0.0 if np.all(tgt == edges[0]) else float("inf")
    edges[0] = -np.inf
    edges[-1] = np.inf
    ref_hist, _ = np.histogram(ref, bins=edges)
    tgt_hist, _ = np.histogram(tgt, bins=edges)
    eps = 1e-6
    ref_p = np.clip(ref_hist / max(ref_hist.sum(), 1), eps, None)
    tgt_p = np.clip(tgt_hist / max(tgt_hist.sum(), 1), eps, None)
    return float(np.sum((tgt_p - ref_p) * np.log(tgt_p / ref_p)))


def compute_shift_metrics(reference: np.ndarray, target: np.ndarray) -> Dict[str, float]:
    """Compute PSI, KS statistic, Wasserstein distance, and SMD (finite values only)."""
    ref = np.asarray(reference, dtype=np.float64)
    tgt = np.asarray(target, dtype=np.float64)
    ref = ref[np.isfinite(ref)]
    tgt = tgt[np.isfinite(tgt)]
    if ref.size == 0 or tgt.size == 0:
        return {"psi": float("nan"), "ks": float("nan"), "wasserstein": float("nan"), "smd": float("nan")}
    ks_stat = float(ks_2samp(ref, tgt).statistic)
    wass = float(wasserstein_distance(ref, tgt))
    pooled_std = float(np.sqrt(0.5 * (ref.var() + tgt.var())))
    smd = 0.0 if pooled_std == 0.0 else float((tgt.mean() - ref.mean()) / pooled_std)
    psi = compute_psi(ref, tgt)
    return {
        "psi": round(psi, 4) if np.isfinite(psi) else psi,
        "ks": round(ks_stat, 4),
        "wasserstein": round(wass, 4),
        "smd": round(smd, 4),
    }


def compute_score_summary(scores: np.ndarray, thresholds: Iterable[float] = (0.05, 0.50)) -> Dict[str, Any]:
    """Summarize raw probability predictions and positive prediction rates at thresholds."""
    arr = np.asarray(scores, dtype=np.float64)
    if arr.size == 0:
        return {"count": 0, "positive_rates": {}}
    q = np.percentile(arr, [1, 5, 25, 50, 75, 95, 99])
    pos_rates = {f"{t:.2f}": round(float((arr >= t).mean()), 4) for t in thresholds}
    return {
        "count": int(arr.size),
        "min": float(arr.min()),
        "max": float(arr.max()),
        "mean": float(arr.mean()),
        "median": float(q[3]),
        "p01": float(q[0]),
        "p05": float(q[1]),
        "p25": float(q[2]),
        "p75": float(q[4]),
        "p95": float(q[5]),
        "p99": float(q[6]),
        "positive_rates": pos_rates,
    }


def select_threshold_validation_only(
    y_val: np.ndarray,
    p_val: np.ndarray,
    *,
    target_fpr: float = 0.02,
) -> float:
    """Choose the threshold maximizing recall on validation data subject to FPR <= target_fpr."""
    y = np.asarray(y_val, dtype=np.int64)
    p = np.asarray(p_val, dtype=np.float64)
    if y.size == 0 or y.size != p.size:
        raise ValueError("y_val and p_val must be non-empty and equal length")
    if not np.all(np.isfinite(p)):
        raise ValueError("p_val contains non-finite values")
    best_thr, best_rec = 0.50, -1.0
    for thr in np.linspace(0.05, 0.99, 95):
        pred = (p >= thr).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        fpr = fp / max(fp + tn, 1)
        rec = tp / max(tp + fn, 1)
        if fpr <= target_fpr and rec > best_rec:
            best_rec, best_thr = rec, float(thr)
    return round(best_thr, 4)


def compute_ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0.0, 1.0, bins + 1)
    tot = 0.0
    n = len(y)
    for i in range(bins):
        m = (p >= edges[i]) & ((p <= edges[i + 1]) if i == bins - 1 else (p < edges[i + 1]))
        c = int(m.sum())
        if c:
            tot += (c / n) * abs(float(p[m].mean()) - float(y[m].mean()))
    return float(tot)


def compute_binary_metrics(y: np.ndarray, p: np.ndarray, thr: float) -> Dict[str, Any]:
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    return {
        "thr": round(float(thr), 4),
        "auc": round(float(roc_auc_score(y, p)), 4),
        "pr": round(float(average_precision_score(y, p)), 4),
        "prec": round(float(prec), 4),
        "rec": round(float(rec), 4),
        "f1": round(float(f1), 4),
        "fpr": round(float(fp / max(fp + tn, 1)), 4),
        "fnr": round(float(fn / max(fn + tp, 1)), 4),
        "brier": round(float(brier_score_loss(y, np.clip(p, 0.0, 1.0))), 4),
        "ece": round(compute_ece(y, p), 4),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
