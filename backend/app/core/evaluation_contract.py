"""Unified, fail-closed evaluation contract for all CyberAI detectors.

Standardizes the reporting contract (not model mathematics) across malware,
network, phishing email, and phishing URL detectors.

Guarantees:
- Missing, None, boolean, non-numeric, NaN, or infinite scores never become 0.
- Invalid/absent labels or empty/single-class inputs never emit fabricated AUC/metrics.
- Raw scores are explicitly distinguished from calibrated probabilities.
- Threshold provenance, model/dataset fingerprints, and duplicate counts are preserved.
- Stratified bootstrap confidence intervals are deterministic (explicit seed).
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

import numpy as np


def sha256_file(path: str | Path) -> Optional[str]:
    """Compute SHA-256 hex digest of a file, returning None if missing."""
    p = Path(path)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint_sequence(values: Sequence[Any]) -> str:
    """Return a deterministic SHA-256 fingerprint over a sequence of records."""
    payload = json.dumps([str(v) for v in values], separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


ALLOWED_SCORE_SEMANTICS = frozenset({
    "raw_probability_estimate",
    "calibrated_probability",
    "raw_anomaly_score",
    "decision_function_margin",
})


def _is_valid_finite_score(val: Any) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
    )


def _is_valid_binary_label(val: Any) -> bool:
    return not isinstance(val, bool) and val in (0, 1)


def _roc_auc_binary(y: np.ndarray, s: np.ndarray) -> Optional[float]:
    """Rank-based ROC-AUC (no sklearn dependency required; handles ties cleanly)."""
    pos = s[y == 1]
    neg = s[y == 0]
    if pos.size == 0 or neg.size == 0:
        return None
    # Exact Mann-Whitney U via average ranks for ties
    order = np.argsort(s, kind="mergesort")
    sorted_s = s[order]
    n = s.size
    ranks = np.empty(n, dtype=np.float64)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sorted_s[j + 1] == sorted_s[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    rank_sum_pos = float(np.sum(ranks[y == 1]))
    n_pos = float(pos.size)
    n_neg = float(neg.size)
    return (rank_sum_pos - n_pos * (n_pos + 1.0) / 2.0) / (n_pos * n_neg)


def _pr_auc_binary(y: np.ndarray, s: np.ndarray) -> Optional[float]:
    """Average precision (step-wise PR-AUC)."""
    n_pos = int(np.sum(y == 1))
    if n_pos == 0 or int(np.sum(y == 0)) == 0:
        return None
    order = np.argsort(-s, kind="mergesort")
    y_sorted = y[order]
    tp = np.cumsum(y_sorted == 1)
    fp = np.cumsum(y_sorted == 0)
    precision = tp / np.maximum(tp + fp, 1)
    recall = tp / n_pos
    # Step-wise integral (equivalent to sklearn average_precision_score)
    recall_prev = np.concatenate(([0.0], recall[:-1]))
    return float(np.sum((recall - recall_prev) * precision))


def _ece_binary(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> Optional[float]:
    """Expected calibration error across equal-width bins in [0, 1]."""
    if y.size == 0 or np.any((p < 0.0) | (p > 1.0)):
        return None
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        if np.any(mask):
            ece += (np.sum(mask) / y.size) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))
    return float(ece)


def _confusion_metrics(
    y: np.ndarray, s: np.ndarray, threshold: float, higher_is_positive: bool = True
) -> Dict[str, Any]:
    pred = (s >= threshold).astype(int) if higher_is_positive else (s <= threshold).astype(int)
    tp = int(np.sum((y == 1) & (pred == 1)))
    fp = int(np.sum((y == 0) & (pred == 1)))
    tn = int(np.sum((y == 0) & (pred == 0)))
    fn = int(np.sum((y == 1) & (pred == 0)))
    prec = tp / (tp + fp) if (tp + fp) > 0 else None
    rec = tp / (tp + fn) if (tp + fn) > 0 else None
    f1 = (2 * prec * rec / (prec + rec)) if (prec is not None and rec is not None and (prec + rec) > 0) else None
    fpr = fp / (fp + tn) if (fp + tn) > 0 else None
    fnr = fn / (fn + tp) if (fn + tp) > 0 else None
    return {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def stratified_bootstrap_ci(
    y: np.ndarray,
    s: np.ndarray,
    threshold: float,
    *,
    n_boot: int = 200,
    seed: int = 42,
    higher_is_positive: bool = True,
) -> Optional[Dict[str, Dict[str, float]]]:
    """Deterministic stratified bootstrap 95% CIs for recall, FPR, and ROC-AUC."""
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    if pos_idx.size < 2 or neg_idx.size < 2:
        return None
    rng = np.random.default_rng(seed)
    aucs: list[float] = []
    recs: list[float] = []
    fprs: list[float] = []
    for _ in range(n_boot):
        bp = rng.choice(pos_idx, size=pos_idx.size, replace=True)
        bn = rng.choice(neg_idx, size=neg_idx.size, replace=True)
        idx = np.concatenate([bp, bn])
        yb, sb = y[idx], s[idx]
        auc_b = _roc_auc_binary(yb, sb)
        cm = _confusion_metrics(yb, sb, threshold, higher_is_positive=higher_is_positive)
        if auc_b is not None:
            aucs.append(auc_b)
        if cm["recall"] is not None:
            recs.append(cm["recall"])
        if cm["false_positive_rate"] is not None:
            fprs.append(cm["false_positive_rate"])
    if not aucs or not recs or not fprs:
        return None
    return {
        "roc_auc": {"p2_5": float(np.percentile(aucs, 2.5)), "p97_5": float(np.percentile(aucs, 97.5))},
        "recall": {"p2_5": float(np.percentile(recs, 2.5)), "p97_5": float(np.percentile(recs, 97.5))},
        "fpr": {"p2_5": float(np.percentile(fprs, 2.5)), "p97_5": float(np.percentile(fprs, 97.5))},
    }


@dataclass(frozen=True)
class EvaluationResult:
    detector: str
    model_version: str
    dataset_id: str
    dataset_version: Optional[str]
    sample_count: int
    positive_count: int
    negative_count: int
    score_semantics: str
    threshold: Optional[float]
    threshold_source: str
    roc_auc: Optional[float]
    pr_auc: Optional[float]
    precision: Optional[float]
    recall: Optional[float]
    f1: Optional[float]
    false_positive_rate: Optional[float]
    false_negative_rate: Optional[float]
    brier_score: Optional[float]
    ece: Optional[float]
    calibration_status: str
    independence_status: str
    limitations: Tuple[str, ...]
    status: str = "EVALUATED"
    model_fingerprint: Optional[str] = None
    scaler_fingerprint: Optional[str] = None
    dataset_fingerprint: Optional[str] = None
    dataset_provenance: Optional[str] = None
    dataset_time_range: Optional[str] = None
    positive_class_label: int = 1
    score_direction: str = "higher_is_positive"
    duplicate_count: int = 0
    class_imbalance_ratio: Optional[float] = None
    confusion_matrix: Optional[Dict[str, int]] = None
    confidence_intervals: Optional[Dict[str, Dict[str, float]]] = None
    group_metrics: Optional[Dict[str, Dict[str, Any]]] = None

    def to_canonical_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_predictions(
    *,
    labels: Sequence[Any],
    scores: Sequence[Any],
    detector: str = "unknown",
    model_version: str = "unknown",
    dataset_id: str = "unknown",
    dataset_version: Optional[str] = None,
    threshold: Optional[float] = 0.5,
    threshold_source: str = "unspecified",
    score_semantics: str = "raw_probability_estimate",
    calibration_status: str = "CALIBRATION_BLOCKED",
    independence_status: str = "INDEPENDENT_VALIDATION_BLOCKED",
    limitations: Sequence[str] = (),
    sample_ids: Optional[Sequence[Any]] = None,
    groups: Optional[Sequence[str]] = None,
    model_fingerprint: Optional[str] = None,
    scaler_fingerprint: Optional[str] = None,
    dataset_provenance: Optional[str] = None,
    dataset_time_range: Optional[str] = None,
    positive_class_label: int = 1,
    higher_is_positive: bool = True,
    n_boot: int = 200,
    seed: int = 42,
) -> EvaluationResult:
    """Evaluate binary predictions strictly and fail-closed.

    Never substitutes 0 for None/NaN/Inf scores and never computes metrics when
    labels are invalid, empty, or single-class.
    """
    lims = list(limitations)
    ds_fp = fingerprint_sequence(sample_ids if sample_ids is not None else labels)

    def _insufficient(reason: str, n: int = 0, pos: int = 0, neg: int = 0, dup: int = 0) -> EvaluationResult:
        if reason not in lims:
            lims.append(reason)
        return EvaluationResult(
            detector=detector,
            model_version=model_version,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            sample_count=n,
            positive_count=pos,
            negative_count=neg,
            score_semantics=score_semantics,
            threshold=threshold,
            threshold_source=threshold_source,
            roc_auc=None,
            pr_auc=None,
            precision=None,
            recall=None,
            f1=None,
            false_positive_rate=None,
            false_negative_rate=None,
            brier_score=None,
            ece=None,
            calibration_status=calibration_status,
            independence_status=independence_status,
            limitations=tuple(lims),
            status="INSUFFICIENT_EVIDENCE",
            model_fingerprint=model_fingerprint,
            scaler_fingerprint=scaler_fingerprint,
            dataset_fingerprint=ds_fp,
            dataset_provenance=dataset_provenance,
            dataset_time_range=dataset_time_range,
            positive_class_label=positive_class_label,
            score_direction="higher_is_positive" if higher_is_positive else "lower_is_positive",
            duplicate_count=dup,
        )

    if positive_class_label not in (0, 1):
        return _insufficient("INVALID_POSITIVE_CLASS_LABEL", n=len(labels))
    if score_semantics not in ALLOWED_SCORE_SEMANTICS:
        return _insufficient("UNSUPPORTED_SCORE_SEMANTICS", n=len(labels))
    if len(labels) == 0 or len(scores) == 0:
        return _insufficient("EMPTY_DATASET")
    if len(labels) != len(scores):
        return _insufficient("LABEL_SCORE_LENGTH_MISMATCH", n=len(labels))
    if any(not _is_valid_binary_label(y) for y in labels):
        return _insufficient("INVALID_BINARY_LABELS", n=len(labels))
    if any(not _is_valid_finite_score(s) for s in scores):
        return _insufficient("MISSING_OR_NON_FINITE_SCORES", n=len(labels))

    dup_count = 0
    if sample_ids is not None:
        if len(sample_ids) != len(labels):
            return _insufficient("SAMPLE_ID_LENGTH_MISMATCH", n=len(labels))
        seen = set()
        for sid in sample_ids:
            key = str(sid)
            if key in seen:
                dup_count += 1
            else:
                seen.add(key)
        if dup_count > 0:
            lims.append(f"DUPLICATE_SAMPLE_IDS_DETECTED:count={dup_count}")

    y = np.asarray([int(v) for v in labels], dtype=np.int64)
    s = np.asarray([float(v) for v in scores], dtype=np.float64)
    pos = int(np.sum(y == 1))
    neg = int(np.sum(y == 0))
    if pos == 0 or neg == 0:
        return _insufficient("SINGLE_CLASS_DATASET", n=y.size, pos=pos, neg=neg, dup=dup_count)

    score_is_prob = bool(np.all((s >= 0.0) & (s <= 1.0))) and "probability" in score_semantics
    roc_auc = _roc_auc_binary(y, s if higher_is_positive else -s)
    pr_auc = _pr_auc_binary(y, s if higher_is_positive else -s)
    brier = float(np.mean((s - y) ** 2)) if score_is_prob else None
    ece = _ece_binary(y, s) if score_is_prob else None

    if threshold is None or not _is_valid_finite_score(threshold):
        return _insufficient("MISSING_OR_INVALID_THRESHOLD", n=y.size, pos=pos, neg=neg, dup=dup_count)

    thr = float(threshold)
    cm = _confusion_metrics(y, s, thr, higher_is_positive=higher_is_positive)
    cis = stratified_bootstrap_ci(
        y, s, thr, n_boot=n_boot, seed=seed, higher_is_positive=higher_is_positive
    )

    group_metrics: Optional[Dict[str, Dict[str, Any]]] = None
    if groups is not None and len(groups) == y.size:
        group_metrics = {}
        g_arr = np.asarray(groups, dtype=object)
        for g in sorted(set(str(x) for x in g_arr)):
            mask = np.asarray([str(x) == g for x in g_arr], dtype=bool)
            yg, sg = y[mask], s[mask]
            gcm = _confusion_metrics(yg, sg, thr, higher_is_positive=higher_is_positive)
            group_metrics[g] = {
                "n": int(yg.size),
                "positive_count": int(np.sum(yg == 1)),
                "negative_count": int(np.sum(yg == 0)),
                "recall": gcm["recall"],
                "fpr": gcm["false_positive_rate"],
                "precision": gcm["precision"],
            }

    return EvaluationResult(
        detector=detector,
        model_version=model_version,
        dataset_id=dataset_id,
        dataset_version=dataset_version,
        sample_count=int(y.size),
        positive_count=pos,
        negative_count=neg,
        score_semantics=score_semantics,
        threshold=thr,
        threshold_source=threshold_source,
        roc_auc=roc_auc,
        pr_auc=pr_auc,
        precision=cm["precision"],
        recall=cm["recall"],
        f1=cm["f1"],
        false_positive_rate=cm["false_positive_rate"],
        false_negative_rate=cm["false_negative_rate"],
        brier_score=brier,
        ece=ece,
        calibration_status=calibration_status,
        independence_status=independence_status,
        limitations=tuple(lims),
        status="EVALUATED",
        model_fingerprint=model_fingerprint,
        scaler_fingerprint=scaler_fingerprint,
        dataset_fingerprint=ds_fp,
        dataset_provenance=dataset_provenance,
        dataset_time_range=dataset_time_range,
        positive_class_label=positive_class_label,
        score_direction="higher_is_positive" if higher_is_positive else "lower_is_positive",
        duplicate_count=dup_count,
        class_imbalance_ratio=float(pos / neg) if neg > 0 else None,
        confusion_matrix=cm["confusion_matrix"],
        confidence_intervals=cis,
        group_metrics=group_metrics,
    )
