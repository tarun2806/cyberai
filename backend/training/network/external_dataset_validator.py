"""Deterministic validator for candidate external network validation datasets (Phase 32).

Strictly read-only: never modifies source dataset files and never silently coerces
incompatible schemas, dtypes, labels, or unverified feature semantics.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from training.network.cicids_diagnostics import map_attack_families, map_binary_labels


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _load_table(path: Path) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() == ".parquet":
        return pd.read_parquet(p)
    if p.suffix.lower() == ".csv":
        return pd.read_csv(p)
    raise ValueError(f"Unsupported dataset format: {p.suffix}")


def _check_provenance(
    metadata: Mapping[str, Any],
    contract: Mapping[str, Any],
) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    for field in contract["required_provenance_fields"]:
        val = metadata.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            findings.append({"code": "MISSING_PROVENANCE_FIELD", "field": field, "detail": f"Required field '{field}' is missing or empty."})

    lic_ref = metadata.get("license_evidence_ref")
    if not lic_ref or (isinstance(lic_ref, str) and not lic_ref.strip()):
        findings.append({"code": "MISSING_LICENSE_EVIDENCE", "field": "license_evidence_ref", "detail": "License evidence reference is required."})

    raw_fmt = metadata.get("raw_input_format")
    if raw_fmt and raw_fmt not in contract["allowed_raw_input_formats"]:
        findings.append({"code": "UNSUPPORTED_RAW_FORMAT", "field": "raw_input_format", "detail": f"Format '{raw_fmt}' not in {contract['allowed_raw_input_formats']}."})

    ext_ver = metadata.get("feature_extractor_version")
    if ext_ver and ext_ver not in contract["supported_feature_extractors"]:
        findings.append({"code": "UNSUPPORTED_EXTRACTOR_VERSION", "field": "feature_extractor_version", "detail": f"Extractor version '{ext_ver}' is not in supported list."})

    exposure = metadata.get("prior_exposure_status")
    if exposure in contract["disallowed_prior_exposure_statuses"]:
        findings.append({"code": "PRIOR_EXPOSURE_DISQUALIFIES_EXTERNAL_EVAL", "field": "prior_exposure_status", "detail": f"Dataset marked '{exposure}' cannot serve as untouched external validation."})

    return findings


def _check_schema_and_values(
    df: pd.DataFrame,
    expected_features: Sequence[str],
    semantic_statuses: Optional[Mapping[str, str]] = None,
) -> Tuple[List[Dict[str, str]], List[Dict[str, Any]]]:
    findings: List[Dict[str, str]] = []
    per_feature: List[Dict[str, Any]] = []

    meta_cols = {"Label", "label", "capture_group", "partition"}
    actual_features = [c for c in df.columns if c not in meta_cols]
    expected_set = set(expected_features)
    actual_set = set(actual_features)

    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set)
    if missing:
        findings.append({"code": "FEATURE_NAME_MISMATCH_MISSING", "field": "columns", "detail": f"Missing {len(missing)} feature(s): {missing[:5]}"})
    if extra:
        findings.append({"code": "FEATURE_NAME_MISMATCH_EXTRA", "field": "columns", "detail": f"Unexpected {len(extra)} extra feature(s): {extra[:5]}"})

    if not missing and not extra and actual_features != list(expected_features):
        findings.append({"code": "FEATURE_ORDER_MISMATCH", "field": "columns", "detail": "Feature column order differs from canonical contract."})

    for col in expected_features:
        sem_status = (semantic_statuses or {}).get(col, "UNKNOWN")
        if col not in df.columns:
            per_feature.append({"feature": col, "present": False, "dtype": None, "non_finite": None, "semantic_status": sem_status})
            continue
        series = df[col]
        is_num = pd.api.types.is_numeric_dtype(series)
        if not is_num:
            findings.append({"code": "FEATURE_DTYPE_INCOMPATIBLE", "field": col, "detail": f"Expected numeric dtype, got {series.dtype}."})
            non_finite = None
        else:
            arr = series.to_numpy(dtype=np.float64)
            non_finite = int((~np.isfinite(arr)).sum())
            if non_finite > 0:
                findings.append({"code": "NON_FINITE_FEATURE_VALUES", "field": col, "detail": f"Found {non_finite} NaN/Inf values."})
        if sem_status != "VERIFIED_EQUIVALENT":
            findings.append({"code": "UNVERIFIED_FEATURE_SEMANTICS", "field": col, "detail": f"Semantic status is '{sem_status}'."})
        per_feature.append({"feature": col, "present": True, "dtype": str(series.dtype), "non_finite": non_finite, "semantic_status": sem_status})

    return findings, per_feature


def _check_capture_groups_and_coverage(
    df: pd.DataFrame,
    label_col: str,
    contract: Mapping[str, Any],
) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    findings: List[Dict[str, str]] = []
    req = contract["capture_group_requirements"]
    major_families = contract["label_rules"]["major_attack_families"]

    if "capture_group" not in df.columns:
        findings.append({"code": "MISSING_CAPTURE_GROUP_METADATA", "field": "capture_group", "detail": "Column 'capture_group' is missing."})
        return findings, {"independent_days_both_classes": 0, "family_coverage": {}}

    y, _ = map_binary_labels(df[label_col].tolist(), strict=True)
    fams = map_attack_families(df[label_col].tolist(), strict=True)
    groups = df["capture_group"].astype(str).to_numpy()

    days_both = 0
    for g in sorted(set(groups)):
        yg = y[groups == g]
        if (yg == 0).any() and (yg == 1).any():
            days_both += 1
    if days_both < req["min_independent_capture_days_with_both_classes"]:
        findings.append({
            "code": "INSUFFICIENT_CAPTURE_DAYS",
            "field": "capture_group",
            "detail": f"Found {days_both} independent capture days with both classes; minimum is {req['min_independent_capture_days_with_both_classes']}.",
        })

    fam_coverage: Dict[str, Dict[str, Any]] = {}
    min_fam_groups = req["min_independent_groups_per_major_family"]
    fams_arr = np.asarray(fams)
    for fam in major_families:
        m = fams_arr == fam
        n_rows = int(m.sum())
        n_groups = int(len(set(groups[m]))) if n_rows else 0
        status = "SUFFICIENT_GROUPS" if n_groups >= min_fam_groups else "INSUFFICIENT_GROUPS"
        fam_coverage[fam] = {"rows": n_rows, "independent_groups": n_groups, "status": status}
        if status != "SUFFICIENT_GROUPS":
            findings.append({
                "code": "INSUFFICIENT_FAMILY_COVERAGE",
                "field": fam,
                "detail": f"Family '{fam}' has {n_groups} independent capture group(s); minimum is {min_fam_groups}.",
            })

    # Optional partition disjointness & cross-partition overlap check
    if "partition" in df.columns:
        parts = df["partition"].astype(str).to_numpy()
        seen_groups: Dict[str, str] = {}
        for g in sorted(set(groups)):
            p_set = sorted(set(parts[groups == g]))
            if len(p_set) > 1:
                findings.append({
                    "code": "PARTITION_GROUP_OVERLAP",
                    "field": "partition",
                    "detail": f"Capture group '{g}' spans multiple partitions: {p_set}.",
                })
            elif p_set:
                seen_groups[g] = p_set[0]

        feat_cols = [c for c in df.columns if c not in {"Label", "label", "capture_group", "partition"}]
        if feat_cols:
            part_hashes: Dict[str, Set[bytes]] = {}
            for p_name in sorted(set(parts)):
                sub_df = df.loc[parts == p_name, feat_cols]
                try:
                    arr = sub_df.to_numpy(dtype=np.float64)
                    part_hashes[p_name] = {row.tobytes() for row in arr}
                except (TypeError, ValueError):
                    part_hashes[p_name] = set()
            p_names = sorted(part_hashes.keys())
            for i in range(len(p_names)):
                for j in range(i + 1, len(p_names)):
                    ov = len(part_hashes[p_names[i]] & part_hashes[p_names[j]])
                    if ov > 0:
                        findings.append({
                            "code": "CROSS_PARTITION_EXACT_OVERLAP",
                            "field": "partition",
                            "detail": f"{ov} exact duplicate feature row(s) overlap between '{p_names[i]}' and '{p_names[j]}'.",
                        })

    return findings, {"independent_days_both_classes": days_both, "family_coverage": fam_coverage}


def validate_external_network_dataset(
    dataset_path: str | Path,
    contract_path: str | Path,
    feature_contract_path: str | Path,
    *,
    metadata_path: Optional[str | Path] = None,
    semantic_statuses: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Validate provenance, schema, feature semantics, labels, capture groups, and integrity.

    Returns a deterministic, structured audit result. Never modifies source dataset files.
    """
    contract = _load_json(Path(contract_path))
    feat_contract = _load_json(Path(feature_contract_path))
    expected_features: List[str] = list(feat_contract["features_ordered"])
    df = _load_table(Path(dataset_path))

    metadata: Dict[str, Any] = _load_json(Path(metadata_path)) if metadata_path else {}
    findings: List[Dict[str, str]] = []
    findings.extend(_check_provenance(metadata, contract))

    # Schema & feature semantics check
    schema_findings, per_feature = _check_schema_and_values(df, expected_features, semantic_statuses)
    findings.extend(schema_findings)

    # Duplicate row check (within dataset)
    present_feats = [c for c in expected_features if c in df.columns]
    dup_count = int(df.duplicated(subset=present_feats).sum()) if present_feats else 0
    if dup_count > 0:
        findings.append({"code": "DUPLICATE_RECORDS", "field": "rows", "detail": f"Found {dup_count} exact duplicate feature row(s)."})

    # Label validation
    label_col = "Label" if "Label" in df.columns else ("label" if "label" in df.columns else "")
    coverage: Dict[str, Any] = {"independent_days_both_classes": 0, "family_coverage": {}}
    if not label_col:
        findings.append({"code": "MISSING_LABEL_COLUMN", "field": "Label", "detail": "Dataset lacks 'Label' or 'label' column."})
    else:
        try:
            map_binary_labels(df[label_col].tolist(), strict=True)
            cov_findings, coverage = _check_capture_groups_and_coverage(df, label_col, contract)
            findings.extend(cov_findings)
        except ValueError as exc:
            findings.append({"code": "INVALID_LABEL_MAPPING", "field": label_col, "detail": str(exc)})

    codes = sorted({f["code"] for f in findings})
    hard_reject_codes = {
        "MISSING_PROVENANCE_FIELD",
        "MISSING_LICENSE_EVIDENCE",
        "UNSUPPORTED_RAW_FORMAT",
        "UNSUPPORTED_EXTRACTOR_VERSION",
        "PRIOR_EXPOSURE_DISQUALIFIES_EXTERNAL_EVAL",
        "FEATURE_NAME_MISMATCH_MISSING",
        "FEATURE_NAME_MISMATCH_EXTRA",
        "FEATURE_ORDER_MISMATCH",
        "FEATURE_DTYPE_INCOMPATIBLE",
        "NON_FINITE_FEATURE_VALUES",
        "MISSING_LABEL_COLUMN",
        "INVALID_LABEL_MAPPING",
        "MISSING_CAPTURE_GROUP_METADATA",
        "PARTITION_GROUP_OVERLAP",
        "CROSS_PARTITION_EXACT_OVERLAP",
    }
    if any(c in hard_reject_codes for c in codes):
        status = "REJECTED"
    elif "UNVERIFIED_FEATURE_SEMANTICS" in codes or "INSUFFICIENT_CAPTURE_DAYS" in codes or "INSUFFICIENT_FAMILY_COVERAGE" in codes:
        status = "PARTIALLY_VERIFIED"
    elif codes:
        status = "PARTIALLY_VERIFIED"
    else:
        status = "ACCEPTED_FOR_EXTERNAL_VALIDATION"

    sem_counts: Dict[str, int] = {}
    for pf in per_feature:
        sem_counts[pf["semantic_status"]] = sem_counts.get(pf["semantic_status"], 0) + 1

    return {
        "contract_id": contract["contract_id"],
        "dataset_path": str(dataset_path),
        "row_count": int(len(df)),
        "duplicate_feature_rows": dup_count,
        "status": status,
        "reason_codes": codes,
        "finding_count": len(findings),
        "findings": findings,
        "semantic_status_counts": sem_counts,
        "coverage": coverage,
        "per_feature": per_feature,
    }
