"""Reproducible, read-only unified evaluation runner for all four CyberAI detectors.

Integrates ``app.core.evaluation_contract.evaluate_predictions`` across:
1. Malware (EMBER v2 LightGBM + StandardScaler, threshold 0.50, alert-only)
2. Network (production 78-feature IsolationForest kept strictly separate from 77-feat candidates)
3. Phishing Email (Regime A matched-period vs. Regime B Nazario_5 kept strictly separate)
4. Phishing URL (PhiUSIIL test @0.69 with live prediction-level www/bare-apex shortcut analysis,
   kept strictly separate from URLSet external @0.50 diagnostic)

Strictly read-only on production artifacts, thresholds, scalers, and policies.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.evaluation_contract import (  # noqa: E402
    EvaluationResult,
    evaluate_predictions,
    fingerprint_sequence,
    sha256_file,
)

CORE8_COLS = [
    "url_length",
    "digit_count",
    "special_count",
    "has_at",
    "has_dash",
    "has_dot",
    "has_double_slash",
    "entropy",
]


def _build_url_evaluations() -> Dict[str, Any]:
    """Run live Core-8 LightGBM inference on local PhiUSIIL test split via evaluation_contract."""
    model_path = REPO_ROOT / "artifacts/models/phishing_url/phishing_url_core8_lgbm_v1.txt"
    scaler_path = REPO_ROOT / "artifacts/models/phishing_url/phishing_url_core8_scaler_v1.joblib"
    manifest_path = REPO_ROOT / "artifacts/models/phishing_url/model_manifest.json"
    phi_path = REPO_ROOT / "data/phishing/processed/url/phiusiil_urls_v1_fe24.parquet"
    ext_path = REPO_ROOT / "data/phishing/processed/url/urlset_legacy_2013_fe24.parquet"

    model_fp = sha256_file(model_path)
    scaler_fp = sha256_file(scaler_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    thr_prod = float(
        manifest.get("evaluation", {})
        .get("core8_lightgbm", {})
        .get("val_selected_threshold_fpr_le_2pct", 0.69)
    )

    out: Dict[str, Any] = {
        "model_version": "core8_lgbm_v1",
        "model_fingerprint": model_fp,
        "scaler_fingerprint": scaler_fp,
        "feature_contract": "phishing_url_core8_v1",
        "runtime_restrictions": ["SCHEME_LESS_URL_INPUT rejected as INSUFFICIENT_EVIDENCE"],
        "legacy_rollback_model": "phishing_url_xgboost_v2.pkl (unchanged)",
    }

    if phi_path.is_file() and model_path.is_file() and scaler_path.is_file():
        df = pd.read_parquet(phi_path)
        test_df = df[df["split"] == "test"].copy() if "split" in df.columns else df.copy()
        test_df = test_df.reset_index(drop=True)
        booster = lgb.Booster(model_file=str(model_path))
        scaler = joblib.load(scaler_path)
        x_scaled = scaler.transform(test_df[CORE8_COLS])
        probs = np.asarray(booster.predict(x_scaled), dtype=np.float64)
        labels = test_df["label"].astype(int).tolist()
        urls = test_df["URL"].astype(str).tolist()

        groups: List[str] = []
        shortcut_buckets: Dict[str, Dict[str, List[float]]] = {}
        shortcut_labels: Dict[str, Dict[str, int]] = {}
        for u, lbl, p in zip(urls, labels, probs.tolist()):
            ul = u.lower()
            has_www = "://www." in ul
            host = (urlparse(ul).hostname or "").strip(".")
            parts = [pt for pt in host.split(".") if pt]
            is_bare_apex = (not has_www) and len(parts) <= 2
            host_kind = "www" if has_www else ("bare_apex" if is_bare_apex else "non_www_subdomain")
            lbl_name = "phishing" if lbl == 1 else "legitimate"
            grp = f"{lbl_name}|{host_kind}"
            groups.append(grp)
            shortcut_buckets.setdefault(grp, {"scores": [], "preds_069": []})
            shortcut_buckets[grp]["scores"].append(float(p))
            shortcut_buckets[grp]["preds_069"].append(1.0 if p >= thr_prod else 0.0)
            shortcut_labels.setdefault(grp, {"label": lbl})

        ev = evaluate_predictions(
            labels=labels,
            scores=probs.tolist(),
            detector="phishing_url",
            model_version="core8_lgbm_v1",
            dataset_id="phiusiil_urls_v1_fe24_test",
            dataset_version="v1",
            dataset_provenance="data/phishing/processed/url/phiusiil_urls_v1_fe24.parquet (split=test)",
            dataset_time_range="historical_phiusiil",
            threshold=thr_prod,
            threshold_source="val_selected_threshold_fpr_le_2pct (frozen)",
            score_semantics="raw_probability_estimate",
            calibration_status="CALIBRATION_BLOCKED",
            independence_status="LIMITED_VALIDATION",
            limitations=(
                "100.00% of legitimate PhiUSIIL URLs contain http(s):// AND ://www. (vs 41.83% of phishing).",
                "Precision-oriented threshold 0.69 yields ~39.89% FNR.",
            ),
            sample_ids=urls,
            groups=groups,
            model_fingerprint=model_fp,
            scaler_fingerprint=scaler_fp,
            n_boot=200,
            seed=42,
        )
        out["phiusiil_internal_test_069"] = ev.to_canonical_dict()

        shortcut_summary: Dict[str, Any] = {}
        for grp in sorted(shortcut_buckets.keys()):
            sc = np.asarray(shortcut_buckets[grp]["scores"], dtype=np.float64)
            pr = np.asarray(shortcut_buckets[grp]["preds_069"], dtype=np.float64)
            lbl = shortcut_labels[grp]["label"]
            shortcut_summary[grp] = {
                "n": int(sc.size),
                "label": lbl,
                "score_mean": round(float(np.mean(sc)), 6),
                "score_median": round(float(np.median(sc)), 6),
                "score_p90": round(float(np.percentile(sc, 90)), 6),
                "predicted_positive_rate_069": round(float(np.mean(pr)), 6),
                "error_rate_069": round(float(np.mean(pr == 1.0) if lbl == 0 else np.mean(pr == 0.0)), 6),
            }
        out["www_and_bare_apex_shortcut_analysis"] = shortcut_summary
    else:
        out["phiusiil_internal_test_069"] = {"status": "DATA_UNAVAILABLE"}

    # External diagnostic (kept strictly separate — threshold 0.50 is NOT production threshold 0.69)
    ext_hist = manifest.get("evaluation", {}).get("core8_lightgbm", {}).get("external_all_0.50")
    out["urlset_external_diagnostic_050"] = {
        "status": "HISTORICAL_DIAGNOSTIC_ONLY",
        "is_production_threshold": False,
        "threshold": 0.50,
        "threshold_source": "historical_urlset_legacy_2013_diagnostic (NOT prod 0.69)",
        "dataset_id": "urlset_legacy_2013_fe24",
        "dataset_exists_locally": ext_path.is_file(),
        "metrics_snapshot": ext_hist,
        "limitations": [
            "Predominantly scheme-less OOD dataset; runtime API rejects scheme-less URLs as INSUFFICIENT_EVIDENCE.",
            "Must never be reported as production-threshold (0.69) performance.",
        ],
    }
    return out


def _build_malware_summary() -> Dict[str, Any]:
    """Wrap verified malware artifact fingerprints & historical EMBER evaluation metadata."""
    model_path = REPO_ROOT / "artifacts/malware/malware_lightgbm_2026_08.pkl"
    scaler_path = REPO_ROOT / "artifacts/scalers/malware_scaler_2026_08.pkl"
    eval_path = REPO_ROOT / "artifacts/training_candidates/malware/malware_generalization_eval_report.json"
    fp3_path = REPO_ROOT / "artifacts/training_candidates/malware/malware_fp_3way_intersection.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.is_file() else {}
    fp3_data = json.loads(fp3_path.read_text(encoding="utf-8")) if fp3_path.is_file() else {}
    return {
        "detector": "malware",
        "model_version": "malware_lightgbm_2026_08",
        "model_fingerprint": sha256_file(model_path),
        "scaler_fingerprint": sha256_file(scaler_path),
        "feature_contract": "ember_v2_pe_static_2381",
        "threshold": 0.50,
        "threshold_source": "production_fixed_0.50",
        "score_semantics": "raw_probability_estimate",
        "score_direction": "higher_is_positive",
        "policy": "alert_only",
        "independence_status": "LIMITED_VALIDATION",
        "calibration_status": "CALIBRATION_BLOCKED",
        "ember_2018_historical": eval_data.get("ember_2018_test_sample", {}).get("metrics_050"),
        "ember_2018_bootstrap_95ci": eval_data.get("ember_2018_test_sample", {}).get("bootstrap_95ci"),
        "ember_2017_dedup_historical": eval_data.get("ember_2017_test_dedup_sample", {}).get("metrics_050"),
        "ember_2017_bootstrap_95ci": eval_data.get("ember_2017_test_dedup_sample", {}).get("bootstrap_95ci"),
        "benign_fp_3way_intersection_reconciled": bool(fp3_data.get("reconciled")),
        "limitations": [
            "EMBER-2018 overlaps stated training source; exact 300k subset hashes unavailable.",
            "Post-2018 external datasets blocked on licensing (BODMAS pending, SOREL-20M WRITTEN_PERMISSION_REQUIRED, EMBER2024 LICENSING_UNVERIFIED + v3 incompatible).",
        ],
    }


def _build_network_summary() -> Dict[str, Any]:
    """Document production 78-feat IsolationForest strictly separate from rejected 77-feat candidates."""
    model_path = REPO_ROOT / "artifacts/network/network_isolation_forest_2026_08_12.pkl"
    scaler_path = REPO_ROOT / "artifacts/scalers/network_scaler_2026_08_12.pkl"
    scaler = joblib.load(scaler_path) if scaler_path.is_file() else None
    model = joblib.load(model_path) if model_path.is_file() else None
    feat_names = list(getattr(scaler, "feature_names_in_", [])) if scaler is not None else []
    return {
        "detector": "network",
        "model_version": "network_isolation_forest_2026_08_12",
        "model_fingerprint": sha256_file(model_path),
        "scaler_fingerprint": sha256_file(scaler_path),
        "feature_count": len(feat_names),
        "feature_names_ordered": feat_names,
        "feature_names_fingerprint": fingerprint_sequence(feat_names),
        "score_semantics": "raw_anomaly_score",
        "score_direction": "lower_is_anomalous_raw_if_score",
        "isolation_forest_offset": float(getattr(model, "offset_", 0.0)) if model is not None else None,
        "isolation_forest_contamination": getattr(model, "contamination", None) if model is not None else None,
        "threshold": None,
        "threshold_source": "unsupervised_isolation_forest_no_calibrated_prob_threshold",
        "status": "NOT_EVALUABLE",
        "independence_status": "INDEPENDENT_VALIDATION_BLOCKED",
        "calibration_status": "CALIBRATION_BLOCKED",
        "candidate_separation_note": "Rejected 77-feature supervised CICIDS candidates are excluded from production evidence.",
        "limitations": [
            "No independently licensed, semantically verified external 78-feature labeled flow dataset locally available.",
            "Upstream CICFlowMeter build provenance unbundled.",
        ],
    }


def _build_email_summary() -> Dict[str, Any]:
    """Document production 41-token email model with strictly separated Regime A vs. Regime B."""
    model_path = REPO_ROOT / "artifacts/phishing/phishing_email_logistic_v2.pkl"
    tfidf_path = REPO_ROOT / "artifacts/scalers/phishing_email_tfidf_v2.pkl"
    vec = joblib.load(tfidf_path) if tfidf_path.is_file() else None
    mdl = joblib.load(model_path) if model_path.is_file() else None
    vocab = sorted(vec.vocabulary_.keys()) if vec is not None else []
    return {
        "detector": "phishing_email",
        "model_version": "phishing_email_logistic_v2",
        "model_fingerprint": sha256_file(model_path),
        "scaler_fingerprint": sha256_file(tfidf_path),
        "vocabulary_size": len(vocab),
        "vocabulary_fingerprint": fingerprint_sequence(vocab),
        "model_intercept": [float(x) for x in getattr(mdl, "intercept_", [])] if mdl is not None else None,
        "shadow_scoring_enabled": False,
        "blocker_id": "BLK-8-001",
        "blocker_status": "OPEN",
        "independence_status": "INDEPENDENT_VALIDATION_BLOCKED",
        "calibration_status": "CALIBRATION_BLOCKED",
        "regimes_kept_separate": True,
        "regime_a_matched_period_chronological": {
            "population_id": "regime_a_matched_period_2000_2005_to_2006_2007",
            "temporal_range": "2000-2005 train -> 2006-2007 eval",
            "reported_roc_auc": 0.5305,
            "reported_zero_vector_rate": 0.5076,
            "source_ref": "docs/ROADMAP.md (historical matched-period evaluation)",
        },
        "regime_b_nazario_5_cross_dataset": {
            "population_id": "regime_b_nazario_5_cross_dataset",
            "temporal_range": "2001-2008 ham vs 2015-2022 phishing (temporally confounded)",
            "reported_roc_auc": 0.8255,
            "reported_precision": 0.7710,
            "reported_recall": 0.7823,
            "reported_fpr": 0.2425,
            "reported_zero_vector_rate": 0.2194,
            "source_ref": "artifacts/training_candidates/email_phase/reports/candidate_model_comparison.md",
        },
        "limitations": [
            "Regime A and Regime B evaluate different populations and must never be directly compared.",
            "41-token template vocabulary causes high zero-vector rates; runtime fails closed when nnz == 0.",
            "No licensed 2023-2026 paired raw-MIME ham/phishing corpus available.",
        ],
    }


def generate_unified_report() -> Dict[str, Any]:
    """Generate the complete deterministic machine-readable evaluation summary."""
    return {
        "schema_version": "cyberai_unified_eval_v1",
        "production_artifacts_modified": False,
        "detectors": {
            "malware": _build_malware_summary(),
            "network": _build_network_summary(),
            "phishing_email": _build_email_summary(),
            "phishing_url": _build_url_evaluations(),
        },
    }


def main() -> int:
    report = generate_unified_report()
    out_path = REPO_ROOT / "artifacts/training_candidates/unified_eval_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    out_path.write_text(text, encoding="utf-8")
    print(f"WROTE={out_path} BYTES={len(text.encode('utf-8'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
