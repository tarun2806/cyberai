"""Phase 13 email dataset qualification, leakage-resistant splits & unified benchmark harness.

STRICT GUARANTEES:
- Never infers missing provenance, licenses, timestamps, or labels.
- Never promotes an unverified dataset to BENCHMARK_READY.
- Never treats missing SPF/DKIM/DMARC metadata as authentication failure.
- Never treats untrusted email-supplied auth headers as verified evidence.
- Produces aggregate privacy-safe diagnostics ONLY (zero raw email bodies, headers, or PII).
- Deterministic, reproducible chronological splits with exact- & near-duplicate leakage guards.
- Does NOT modify production models, thresholds, API contracts, or shadow settings.
"""
from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Literal, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)

QualificationStatus = Literal[
    "UNVERIFIED",
    "PROVENANCE_VERIFIED",
    "LICENSE_VERIFIED",
    "SCHEMA_VALIDATED",
    "QUALITY_VALIDATED",
    "BENCHMARK_READY",
    "REJECTED",
]

VALID_STATUSES: Set[str] = {
    "UNVERIFIED",
    "PROVENANCE_VERIFIED",
    "LICENSE_VERIFIED",
    "SCHEMA_VALIDATED",
    "QUALITY_VALIDATED",
    "BENCHMARK_READY",
    "REJECTED",
}

_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class DatasetManifestEntry:
    dataset_id: str
    version: str
    file_path: str
    source_url: Optional[str]
    license: Optional[str]
    permitted_usage: Optional[str]
    acquisition_date: Optional[str]
    verified_date_range: Optional[str]
    is_modern_2023_2026: bool
    label_mapping: Dict[str, int]
    label_provenance: Optional[str]
    raw_mime_available: bool
    html_available: bool
    plain_text_available: bool
    header_availability: str
    sha256: Optional[str]
    message_count: int
    class_distribution: Dict[str, int]
    known_limitations: List[str] = field(default_factory=list)
    qualification_status: QualificationStatus = "UNVERIFIED"


def validate_manifest_entry(
    entry: DatasetManifestEntry,
    *,
    repo_root: Optional[Path] = None,
    verify_checksum_on_disk: bool = True,
) -> Tuple[bool, List[str]]:
    """Validate manifest entry strictly. Rejects BENCHMARK_READY if any required gate fails."""
    errors: List[str] = []

    if not entry.dataset_id or not entry.version:
        errors.append("MISSING_ID_OR_VERSION")
    if entry.qualification_status not in VALID_STATUSES:
        errors.append(f"INVALID_STATUS:{entry.qualification_status}")
    if not isinstance(entry.message_count, int) or entry.message_count < 0:
        errors.append("INVALID_MESSAGE_COUNT")
    if entry.label_mapping:
        vals = set(entry.label_mapping.values())
        if not vals.issubset({0, 1}):
            errors.append("INVALID_LABEL_MAPPING_VALUES")
    else:
        errors.append("MISSING_LABEL_MAPPING")

    if entry.qualification_status == "BENCHMARK_READY":
        if not entry.source_url:
            errors.append("BENCHMARK_READY_MISSING_SOURCE_URL")
        if not entry.license or entry.license.upper() in ("UNKNOWN", "UNVERIFIED", "NONE"):
            errors.append("BENCHMARK_READY_UNVERIFIED_LICENSE")
        if not entry.verified_date_range or "unknown" in entry.verified_date_range.lower():
            errors.append("BENCHMARK_READY_MISSING_DATE_RANGE")
        if not entry.label_provenance:
            errors.append("BENCHMARK_READY_MISSING_LABEL_PROVENANCE")
        if not entry.sha256 or len(entry.sha256) != 64:
            errors.append("BENCHMARK_READY_MISSING_SHA256")
        if entry.message_count == 0 or not entry.class_distribution:
            errors.append("BENCHMARK_READY_EMPTY_DATASET")
        elif len(entry.class_distribution) < 2:
            errors.append("BENCHMARK_READY_SINGLE_CLASS")

    if verify_checksum_on_disk and entry.sha256:
        base = repo_root or Path.cwd()
        target = base / entry.file_path
        if target.exists():
            actual = sha256_file(target)
            if actual != entry.sha256:
                errors.append("CHECKSUM_MISMATCH")
        else:
            errors.append("DATASET_FILE_NOT_FOUND")

    return (len(errors) == 0), errors


def _exact_hash(text: str) -> str:
    norm = _WS_RE.sub(" ", (text or "").strip().lower())
    return hashlib.sha256(norm.encode("utf-8", errors="replace")).hexdigest()


def _near_dup_signature(text: str) -> str:
    """Fast deterministic token-sorted fingerprint for near-duplicate grouping (no raw text kept)."""
    cleaned = _NON_ALNUM_RE.sub(" ", (text or "").lower())
    tokens = sorted({tok for tok in cleaned.split() if len(tok) >= 4})[:24]
    return hashlib.sha256(" ".join(tokens).encode("utf-8", errors="replace")).hexdigest()[:16]


def validate_email_dataset(
    df: pd.DataFrame,
    *,
    text_col: str = "text",
    label_col: str = "label",
    timestamp_col: Optional[str] = "date",
    message_id_col: Optional[str] = "message_id",
    content_type_col: Optional[str] = "content_types",
    auth_header_col: Optional[str] = None,
) -> Dict[str, Any]:
    """Return privacy-safe aggregate data-quality metrics (zero raw email content or PII)."""
    errors: List[str] = []
    if text_col not in df.columns:
        errors.append(f"MISSING_COLUMN:{text_col}")
    if label_col not in df.columns:
        errors.append(f"MISSING_COLUMN:{label_col}")
    if errors:
        return {"valid": False, "errors": errors, "row_count": int(len(df))}

    n = int(len(df))
    labels = pd.to_numeric(df[label_col], errors="coerce")
    null_labels = int(labels.isna().sum())
    invalid_labels = int((~labels.dropna().isin([0, 1])).sum())
    class_counts = {
        str(int(k)): int(v)
        for k, v in labels.dropna().isin([0, 1]).groupby(labels.dropna()).sum().items()
        if int(k) in (0, 1)
    }

    texts = df[text_col].fillna("").astype(str)
    empty_count = int((texts.str.strip().str.len() == 0).sum())
    exact_hashes = texts.map(_exact_hash)
    near_sigs = texts.map(_near_dup_signature)
    exact_dup_count = int(n - exact_hashes.nunique())
    near_dup_count = int(n - near_sigs.nunique())

    # Timestamp validity & timezone check
    ts_valid = 0
    ts_missing = n
    ts_min: Optional[str] = None
    ts_max: Optional[str] = None
    if timestamp_col and timestamp_col in df.columns:
        raw_ts = df[timestamp_col]
        ts_missing = int(raw_ts.isna().sum())
        parsed_ts = pd.to_datetime(raw_ts, errors="coerce", utc=True)
        valid_ts = parsed_ts.dropna()
        ts_valid = int(len(valid_ts))
        if ts_valid:
            ts_min = valid_ts.min().isoformat()
            ts_max = valid_ts.max().isoformat()

    # Message-ID duplicates (if column provided)
    msg_id_dups: Optional[int] = None
    if message_id_col and message_id_col in df.columns:
        non_null_ids = df[message_id_col].dropna().astype(str)
        msg_id_dups = int(len(non_null_ids) - non_null_ids.nunique())

    # HTML/plain-text availability
    html_count = 0
    if content_type_col and content_type_col in df.columns:
        html_count = int(df[content_type_col].fillna("").astype(str).str.contains("html", case=False).sum())

    # Malformed URL count (missing scheme/host inside http-like tokens)
    malformed_urls = 0
    total_urls = 0
    for txt in texts:
        for u in _URL_RE.findall(txt):
            total_urls += 1
            if "://" not in u or "." not in u.split("://", 1)[-1].split("/", 1)[0]:
                malformed_urls += 1

    # Explicitly separate missing auth metadata from auth failures; mark raw headers untrusted
    auth_status = "MISSING_NOT_FAILURE"
    if auth_header_col and auth_header_col in df.columns:
        present = int(df[auth_header_col].notna().sum())
        auth_status = "UNTRUSTED_HEADER_PRESENT" if present > 0 else "MISSING_NOT_FAILURE"

    return {
        "valid": (null_labels == 0 and invalid_labels == 0 and n > 0),
        "errors": errors,
        "row_count": n,
        "null_labels": null_labels,
        "invalid_labels": invalid_labels,
        "class_distribution": class_counts,
        "empty_messages": empty_count,
        "exact_duplicate_count": exact_dup_count,
        "exact_duplicate_rate": round(exact_dup_count / max(n, 1), 4),
        "near_duplicate_count": near_dup_count,
        "near_duplicate_rate": round(near_dup_count / max(n, 1), 4),
        "duplicate_message_ids": msg_id_dups,
        "timestamp_valid_count": ts_valid,
        "timestamp_missing_count": ts_missing,
        "timestamp_min_utc": ts_min,
        "timestamp_max_utc": ts_max,
        "html_count": html_count,
        "plain_count": int(n - html_count),
        "url_count_total": total_urls,
        "malformed_url_count": malformed_urls,
        "auth_metadata_status": auth_status,
    }


def build_leakage_resistant_splits(
    df: pd.DataFrame,
    *,
    text_col: str = "text",
    timestamp_col: str = "date",
    sender_domain_col: Optional[str] = None,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> Dict[str, Any]:
    """Build deterministic chronological train/val/test splits with zero duplicate leakage.

    Any exact- or near-duplicate group (and optional sender-domain group) is assigned
    to its earliest chronological partition so later partitions never leak into earlier ones
    or share duplicate content across splits.
    """
    if len(df) < 3:
        raise ValueError("DATASET_TOO_SMALL_FOR_SPLIT")
    if timestamp_col not in df.columns:
        raise ValueError(f"MISSING_TIMESTAMP_COLUMN:{timestamp_col}")
    if text_col not in df.columns:
        raise ValueError(f"MISSING_TEXT_COLUMN:{text_col}")

    work = df.copy()
    work["_ts"] = pd.to_datetime(work[timestamp_col], errors="coerce", utc=True)
    if work["_ts"].isna().any():
        raise ValueError("MISSING_OR_INVALID_TIMESTAMPS")

    work["_exact"] = work[text_col].fillna("").astype(str).map(_exact_hash)
    work["_near"] = work[text_col].fillna("").astype(str).map(_near_dup_signature)

    # Sort chronologically (stable) and assign groups by first occurrence
    work = work.sort_values("_ts", kind="mergesort")
    n = len(work)
    train_cut = max(1, int(round(n * train_frac)))
    val_cut = max(train_cut + 1, int(round(n * (train_frac + val_frac))))
    val_cut = min(val_cut, n - 1)

    group_split: Dict[str, str] = {}
    domain_split: Dict[str, str] = {}
    assignments: List[str] = []
    dropped_cross_split = 0

    for rank, (_, row) in enumerate(work.iterrows()):
        raw_split = "train" if rank < train_cut else ("val" if rank < val_cut else "test")
        exact_k = f"e:{row['_exact']}"
        near_k = f"n:{row['_near']}"

        if exact_k in group_split:
            assigned = group_split[exact_k]
            if assigned != raw_split:
                dropped_cross_split += 1
                assignments.append("dropped_leakage")
                continue
        elif near_k in group_split:
            assigned = group_split[near_k]
            if assigned != raw_split:
                dropped_cross_split += 1
                assignments.append("dropped_leakage")
                continue
        elif sender_domain_col and sender_domain_col in work.columns and pd.notna(row[sender_domain_col]):
            dom = str(row[sender_domain_col]).strip().lower()
            if dom in domain_split and domain_split[dom] != raw_split:
                dropped_cross_split += 1
                assignments.append("dropped_leakage")
                continue
            domain_split.setdefault(dom, raw_split)
            assigned = raw_split
        else:
            assigned = raw_split

        group_split.setdefault(exact_k, assigned)
        group_split.setdefault(near_k, assigned)
        assignments.append(assigned)

    work["_split"] = assignments
    train_idx = work.index[work["_split"] == "train"].tolist()
    val_idx = work.index[work["_split"] == "val"].tolist()
    test_idx = work.index[work["_split"] == "test"].tolist()

    return {
        "train_indices": train_idx,
        "val_indices": val_idx,
        "test_indices": test_idx,
        "dropped_cross_split_leakage": dropped_cross_split,
    }


def verify_no_split_leakage(
    df: pd.DataFrame,
    split_result: Dict[str, Any],
    *,
    text_col: str = "text",
) -> Tuple[bool, Dict[str, int]]:
    """Verify zero exact- or near-duplicate overlap between train, val, and test splits."""
    pairs = [("train_indices", "val_indices"), ("train_indices", "test_indices"), ("val_indices", "test_indices")]
    overlaps: Dict[str, int] = {}
    for a_key, b_key in pairs:
        a_idx = split_result[a_key]
        b_idx = split_result[b_key]
        a_exact = set(df.loc[a_idx, text_col].fillna("").astype(str).map(_exact_hash))
        b_exact = set(df.loc[b_idx, text_col].fillna("").astype(str).map(_exact_hash))
        a_near = set(df.loc[a_idx, text_col].fillna("").astype(str).map(_near_dup_signature))
        b_near = set(df.loc[b_idx, text_col].fillna("").astype(str).map(_near_dup_signature))
        tag = f"{a_key.replace('_indices','')}_{b_key.replace('_indices','')}"
        overlaps[f"exact_{tag}"] = len(a_exact & b_exact)
        overlaps[f"near_{tag}"] = len(a_near & b_near)
    clean = all(v == 0 for v in overlaps.values())
    return clean, overlaps


def _compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    total = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & ((y_prob <= bins[i + 1]) if i == n_bins - 1 else (y_prob < bins[i + 1]))
        c = int(mask.sum())
        if c:
            total += (c / max(n, 1)) * abs(float(y_prob[mask].mean()) - float(y_true[mask].mean()))
    return float(total)


def compute_slice_metrics(
    y_true: Sequence[int],
    y_prob: Sequence[Optional[float]],
    *,
    zero_vectors: Optional[Sequence[bool]] = None,
    threshold: float = 0.50,
    min_subgroup_size: int = 20,
) -> Dict[str, Any]:
    """Compute metrics ONLY when sample count & both classes support reliable reporting."""
    n_total = len(y_true)
    if n_total == 0:
        return {"status": "EMPTY_SUBGROUP", "n": 0, "pos": 0, "neg": 0, "coverage": 0.0}

    zv = list(zero_vectors) if zero_vectors is not None else [False] * n_total
    valid_y: List[int] = []
    valid_p: List[float] = []
    insufficient = 0
    for yt, yp, is_zv in zip(y_true, y_prob, zv):
        if is_zv or yp is None or isinstance(yp, bool) or not math.isfinite(float(yp)):
            insufficient += 1
            continue
        f = float(yp)
        if f < 0.0 or f > 1.0:
            insufficient += 1
            continue
        valid_y.append(int(yt))
        valid_p.append(f)

    n_valid = len(valid_y)
    zv_rate = round(sum(1 for x in zv if x) / n_total, 4)
    ins_rate = round(insufficient / n_total, 4)
    coverage = round(n_valid / n_total, 4)

    if n_valid < min_subgroup_size:
        return {
            "status": "INSUFFICIENT_SUBGROUP_SIZE",
            "n": n_total,
            "n_valid": n_valid,
            "coverage": coverage,
            "zero_vector_rate": zv_rate,
            "insufficient_evidence_rate": ins_rate,
        }

    ya = np.asarray(valid_y, dtype=int)
    pa = np.asarray(valid_p, dtype=float)
    pos = int((ya == 1).sum())
    neg = int((ya == 0).sum())
    if pos == 0 or neg == 0:
        return {
            "status": "SINGLE_CLASS_SUBGROUP",
            "n": n_total,
            "n_valid": n_valid,
            "pos": pos,
            "neg": neg,
            "coverage": coverage,
            "zero_vector_rate": zv_rate,
            "insufficient_evidence_rate": ins_rate,
        }

    pred = (pa >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(ya, pred, labels=[0, 1]).ravel()
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    fpr = fp / max(fp + tn, 1)
    fnr = fn / max(fn + tp, 1)

    return {
        "status": "OK",
        "n": n_total,
        "n_valid": n_valid,
        "pos": pos,
        "neg": neg,
        "coverage": coverage,
        "zero_vector_rate": zv_rate,
        "insufficient_evidence_rate": ins_rate,
        "roc_auc": round(float(roc_auc_score(ya, pa)), 4),
        "pr_auc": round(float(average_precision_score(ya, pa)), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1": round(float(f1), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "brier": round(float(brier_score_loss(ya, pa)), 4),
        "ece": round(_compute_ece(ya, pa), 4),
    }


def evaluate_predictions_with_subgroups(
    y_true: Sequence[int],
    y_prob: Sequence[Optional[float]],
    subgroups: Dict[str, Sequence[bool]],
    *,
    zero_vectors: Optional[Sequence[bool]] = None,
    threshold: float = 0.50,
    min_subgroup_size: int = 20,
) -> Dict[str, Any]:
    """Unified benchmark harness returning overall + guarded subgroup metrics."""
    overall = compute_slice_metrics(
        y_true,
        y_prob,
        zero_vectors=zero_vectors,
        threshold=threshold,
        min_subgroup_size=min_subgroup_size,
    )
    zv = list(zero_vectors) if zero_vectors is not None else [False] * len(y_true)
    sg_out: Dict[str, Dict[str, Any]] = {}
    for name, mask in subgroups.items():
        idxs = [i for i, keep in enumerate(mask) if keep]
        sg_out[name] = compute_slice_metrics(
            [y_true[i] for i in idxs],
            [y_prob[i] for i in idxs],
            zero_vectors=[zv[i] for i in idxs],
            threshold=threshold,
            min_subgroup_size=min_subgroup_size,
        )
    return {"overall": overall, "subgroups": sg_out}
