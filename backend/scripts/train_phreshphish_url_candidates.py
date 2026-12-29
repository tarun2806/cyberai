"""Controlled, isolated Phishing URL candidate training & evaluation on PhreshPhish v1.0.1.

Strictly read-only on production artifacts (artifacts/models/phishing_url/ and
artifacts/artifacts_manifest.json are never modified).

Saves candidate models and reproducible evaluation JSON under:
    artifacts/training_candidates/phishing_url_phreshphish/
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import math
import pathlib
import sys
from collections import Counter
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.evaluation_contract import evaluate_predictions, sha256_file  # noqa: E402

DATA_DIR = REPO_ROOT / "data/phishing/external_eval/phreshphish"
OUT_DIR = REPO_ROOT / "artifacts/training_candidates/phishing_url_phreshphish"
PROD_MODEL = REPO_ROOT / "artifacts/models/phishing_url/phishing_url_core8_lgbm_v1.txt"
PROD_SCALER = REPO_ROOT / "artifacts/models/phishing_url/phishing_url_core8_scaler_v1.joblib"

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

LEX20_COLS = [
    "url_length",
    "host_length",
    "path_length",
    "query_length",
    "is_https",
    "digit_count",
    "digit_ratio",
    "special_count",
    "special_ratio",
    "has_at",
    "dash_count",
    "underscore_count",
    "dot_count",
    "slash_count",
    "query_param_count",
    "subdomain_depth",
    "is_ip_host",
    "has_punycode",
    "url_entropy",
    "host_entropy",
]


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    n = len(s)
    c = Counter(s)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def _is_ip(host: str) -> int:
    if not host:
        return 0
    try:
        ipaddress.ip_address(host.strip("[]"))
        return 1
    except ValueError:
        return 0


def extract_core8(u: str) -> Dict[str, float]:
    return {
        "url_length": float(len(u)),
        "digit_count": float(sum(ch.isdigit() for ch in u)),
        "special_count": float(sum(not ch.isalnum() for ch in u)),
        "has_at": float("@" in u),
        "has_dash": float("-" in u),
        "has_dot": float("." in u),
        "has_double_slash": float("//" in u),
        "entropy": float(_entropy(u)),
    }


def extract_lex20(u: str) -> Dict[str, float]:
    parsed = urlparse(u)
    host = (parsed.hostname or "").lower().strip(".")
    path = parsed.path or ""
    query = parsed.query or ""
    ulen = max(len(u), 1)
    digits = sum(ch.isdigit() for ch in u)
    specials = sum(not ch.isalnum() for ch in u)
    parts = [p for p in host.split(".") if p]
    return {
        "url_length": float(len(u)),
        "host_length": float(len(host)),
        "path_length": float(len(path)),
        "query_length": float(len(query)),
        "is_https": float(parsed.scheme.lower() == "https"),
        "digit_count": float(digits),
        "digit_ratio": float(digits / ulen),
        "special_count": float(specials),
        "special_ratio": float(specials / ulen),
        "has_at": float("@" in u),
        "dash_count": float(u.count("-")),
        "underscore_count": float(u.count("_")),
        "dot_count": float(u.count(".")),
        "slash_count": float(u.count("/")),
        "query_param_count": float(query.count("&") + (1 if query else 0)),
        "subdomain_depth": float(max(len(parts) - 2, 0)),
        "is_ip_host": float(_is_ip(host)),
        "has_punycode": float("xn--" in host),
        "url_entropy": float(_entropy(u)),
        "host_entropy": float(_entropy(host)),
    }


def _host_norm(u: str) -> str:
    return (urlparse(u.lower()).hostname or "").strip(".")


def _host_kind(u: str) -> str:
    ul = u.lower()
    if "://www." in ul:
        return "www"
    parts = [p for p in _host_norm(ul).split(".") if p]
    return "bare_apex" if len(parts) <= 2 else "non_www_subdomain"


def _select_threshold_val_only(y_val: np.ndarray, p_val: np.ndarray, max_fpr: float = 0.05) -> float:
    """Pick the lowest threshold on validation achieving FPR <= max_fpr (never touches test)."""
    best_thr = 0.50
    best_rec = -1.0
    for thr in np.linspace(0.05, 0.95, 91):
        pred = (p_val >= thr).astype(int)
        neg = (y_val == 0)
        pos = (y_val == 1)
        fpr = float(pred[neg].mean()) if neg.any() else 1.0
        rec = float(pred[pos].mean()) if pos.any() else 0.0
        if fpr <= max_fpr and rec > best_rec:
            best_rec = rec
            best_thr = float(round(thr, 2))
    return best_thr


def _subgroup_summary(probs: np.ndarray, labels: List[int], host_kinds: List[str], thr: float) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    groups = [("phishing" if l == 1 else "legitimate") + "|" + hk for l, hk in zip(labels, host_kinds)]
    for g in sorted(set(groups)):
        mask = np.array([x == g for x in groups])
        sg = probs[mask]
        lbl = 1 if g.startswith("phishing|") else 0
        pr = (sg >= thr).astype(int)
        out[g] = {
            "n": int(mask.sum()),
            "score_mean": round(float(sg.mean()), 4),
            "score_median": round(float(np.median(sg)), 4),
            "pred_pos_rate": round(float(pr.mean()), 4),
            "error_rate": round(float((pr == 1).mean() if lbl == 0 else (pr == 0).mean()), 4),
        }
    return out


def _domain_bucket(host: str) -> int:
    return int(hashlib.sha256(host.encode("utf-8")).hexdigest()[:8], 16) % 10


def _train_lgbm(x_tr: np.ndarray, y_tr: np.ndarray, x_va: np.ndarray, y_va: np.ndarray) -> lgb.Booster:
    params = {
        "objective": "binary",
        "metric": "binary_logloss",
        "learning_rate": 0.05,
        "num_leaves": 31,
        "min_child_samples": 20,
        "feature_fraction": 0.9,
        "bagging_fraction": 0.8,
        "bagging_freq": 1,
        "seed": 42,
        "verbose": -1,
        "n_jobs": 4,
    }
    dtr = lgb.Dataset(x_tr, label=y_tr)
    dva = lgb.Dataset(x_va, label=y_va, reference=dtr)
    return lgb.train(
        params,
        dtr,
        num_boost_round=400,
        valid_sets=[dva],
        callbacks=[lgb.early_stopping(stopping_rounds=40, verbose=False)],
    )


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tr_dfs = [
        pd.read_parquet(p)
        for p in sorted(DATA_DIR.glob("train_*_metadata.parquet"))
    ]
    te_dfs = [
        pd.read_parquet(p)
        for p in sorted(DATA_DIR.glob("test_*_metadata.parquet"))
    ]
    raw_tr = pd.concat(tr_dfs, ignore_index=True).drop_duplicates(subset=["sha256"]).reset_index(drop=True)
    raw_te = pd.concat(te_dfs, ignore_index=True).drop_duplicates(subset=["sha256"]).reset_index(drop=True)

    for d in (raw_tr, raw_te):
        d["url"] = d["url"].astype(str).str.strip()
        d["label_bin"] = (d["label"].astype(str).str.lower() == "phish").astype(int)
        d["has_scheme"] = d["url"].str.lower().str.startswith(("http://", "https://"))
        d["host_norm"] = d["url"].map(_host_norm)
        d["host_kind"] = d["url"].map(_host_kind)

    tr_sc = raw_tr[raw_tr["has_scheme"]].copy().reset_index(drop=True)
    te_sc = raw_te[raw_te["has_scheme"]].copy().reset_index(drop=True)

    # Strict domain-disjoint split inside train (80% train / 20% val)
    tr_sc["bucket"] = tr_sc["host_norm"].map(_domain_bucket)
    fit_df = tr_sc[tr_sc["bucket"] < 8].reset_index(drop=True)
    val_df = tr_sc[tr_sc["bucket"] >= 8].reset_index(drop=True)

    # Strict domain-disjoint exclusion on untouched temporal test
    train_hosts = set(tr_sc["host_norm"])
    overlap_rows = int(te_sc["host_norm"].isin(train_hosts).sum())
    test_df = te_sc[~te_sc["host_norm"].isin(train_hosts)].reset_index(drop=True)

    y_fit = fit_df["label_bin"].to_numpy()
    y_val = val_df["label_bin"].to_numpy()
    y_test = test_df["label_bin"].to_numpy()
    test_ids = test_df["sha256"].tolist()
    test_hks = test_df["host_kind"].tolist()
    test_groups = [("phishing" if l == 1 else "legitimate") + "|" + hk for l, hk in zip(y_test.tolist(), test_hks)]
    test_range = f"{test_df['date'].min()} to {test_df['date'].max()}"

    results: Dict[str, Any] = {
        "split_audit": {
            "fit_rows": int(len(fit_df)),
            "fit_benign": int((y_fit == 0).sum()),
            "fit_phish": int((y_fit == 1).sum()),
            "val_rows": int(len(val_df)),
            "val_benign": int((y_val == 0).sum()),
            "val_phish": int((y_val == 1).sum()),
            "test_rows_before_host_dedup": int(len(te_sc)),
            "test_host_overlaps_excluded": overlap_rows,
            "test_rows_untouched_disjoint": int(len(test_df)),
            "test_benign": int((y_test == 0).sum()),
            "test_phish": int((y_test == 1).sum()),
            "fit_date_range": f"{fit_df['date'].min()} to {fit_df['date'].max()}",
            "test_date_range": test_range,
        },
        "production_artifacts_modified": False,
        "models": {},
    }

    # 1. Baseline: Unmodified production core8_lgbm_v1 @0.69
    prod_booster = lgb.Booster(model_file=str(PROD_MODEL))
    prod_scaler = joblib.load(PROD_SCALER)
    x_test_c8_raw = pd.DataFrame([extract_core8(u) for u in test_df["url"]], columns=CORE8_COLS)
    p_prod = np.asarray(prod_booster.predict(prod_scaler.transform(x_test_c8_raw)), dtype=np.float64)
    ev_prod = evaluate_predictions(
        labels=y_test.tolist(),
        scores=p_prod.tolist(),
        detector="phishing_url",
        model_version="core8_lgbm_v1_PROD_UNMODIFIED",
        dataset_id="phreshphish_v1_0_1_disjoint_temporal_test",
        dataset_time_range=test_range,
        threshold=0.69,
        threshold_source="production_core8_lgbm_v1_frozen_0.69",
        score_semantics="raw_probability_estimate",
        calibration_status="CALIBRATION_BLOCKED",
        independence_status="INDEPENDENT_DISJOINT_2025_TEST",
        sample_ids=test_ids,
        groups=test_groups,
        model_fingerprint=sha256_file(PROD_MODEL),
        scaler_fingerprint=sha256_file(PROD_SCALER),
        n_boot=200,
        seed=42,
    )
    results["models"]["prod_core8_lgbm_v1_069"] = {
        "evaluation": ev_prod.to_canonical_dict(),
        "subgroups": _subgroup_summary(p_prod, y_test.tolist(), test_hks, 0.69),
    }

    # 2. Candidate A: Retrained Core-8 LightGBM on PhreshPhish
    sc_a = StandardScaler()
    x_fit_c8 = sc_a.fit_transform(pd.DataFrame([extract_core8(u) for u in fit_df["url"]], columns=CORE8_COLS))
    x_val_c8 = sc_a.transform(pd.DataFrame([extract_core8(u) for u in val_df["url"]], columns=CORE8_COLS))
    x_test_c8 = sc_a.transform(x_test_c8_raw)
    bst_a = _train_lgbm(x_fit_c8, y_fit, x_val_c8, y_val)
    p_val_a = np.asarray(bst_a.predict(x_val_c8), dtype=np.float64)
    p_test_a = np.asarray(bst_a.predict(x_test_c8), dtype=np.float64)
    thr_a = _select_threshold_val_only(y_val, p_val_a, max_fpr=0.05)
    bst_a_path = OUT_DIR / "cand_phreshphish_core8_lgbm.txt"
    sc_a_path = OUT_DIR / "cand_phreshphish_core8_scaler.joblib"
    bst_a.save_model(str(bst_a_path))
    joblib.dump(sc_a, sc_a_path)
    ev_a = evaluate_predictions(
        labels=y_test.tolist(),
        scores=p_test_a.tolist(),
        detector="phishing_url",
        model_version="cand_phreshphish_core8_lgbm",
        dataset_id="phreshphish_v1_0_1_disjoint_temporal_test",
        dataset_time_range=test_range,
        threshold=thr_a,
        threshold_source="val_only_fpr_le_5pct",
        score_semantics="raw_probability_estimate",
        calibration_status="CALIBRATION_BLOCKED",
        independence_status="INDEPENDENT_DISJOINT_2025_TEST",
        sample_ids=test_ids,
        groups=test_groups,
        model_fingerprint=sha256_file(bst_a_path),
        scaler_fingerprint=sha256_file(sc_a_path),
        n_boot=200,
        seed=42,
    )
    results["models"]["cand_phreshphish_core8_lgbm"] = {
        "evaluation": ev_a.to_canonical_dict(),
        "subgroups": _subgroup_summary(p_test_a, y_test.tolist(), test_hks, thr_a),
    }

    # 3. Candidate B: Richer 20-feature lexical LightGBM on PhreshPhish
    sc_b = StandardScaler()
    x_fit_l20 = sc_b.fit_transform(pd.DataFrame([extract_lex20(u) for u in fit_df["url"]], columns=LEX20_COLS))
    x_val_l20 = sc_b.transform(pd.DataFrame([extract_lex20(u) for u in val_df["url"]], columns=LEX20_COLS))
    x_test_l20 = sc_b.transform(pd.DataFrame([extract_lex20(u) for u in test_df["url"]], columns=LEX20_COLS))
    bst_b = _train_lgbm(x_fit_l20, y_fit, x_val_l20, y_val)
    p_val_b = np.asarray(bst_b.predict(x_val_l20), dtype=np.float64)
    p_test_b = np.asarray(bst_b.predict(x_test_l20), dtype=np.float64)
    thr_b = _select_threshold_val_only(y_val, p_val_b, max_fpr=0.05)
    bst_b_path = OUT_DIR / "cand_phreshphish_lex20_lgbm.txt"
    sc_b_path = OUT_DIR / "cand_phreshphish_lex20_scaler.joblib"
    bst_b.save_model(str(bst_b_path))
    joblib.dump(sc_b, sc_b_path)
    ev_b = evaluate_predictions(
        labels=y_test.tolist(),
        scores=p_test_b.tolist(),
        detector="phishing_url",
        model_version="cand_phreshphish_lex20_lgbm",
        dataset_id="phreshphish_v1_0_1_disjoint_temporal_test",
        dataset_time_range=test_range,
        threshold=thr_b,
        threshold_source="val_only_fpr_le_5pct",
        score_semantics="raw_probability_estimate",
        calibration_status="CALIBRATION_BLOCKED",
        independence_status="INDEPENDENT_DISJOINT_2025_TEST",
        sample_ids=test_ids,
        groups=test_groups,
        model_fingerprint=sha256_file(bst_b_path),
        scaler_fingerprint=sha256_file(sc_b_path),
        n_boot=200,
        seed=42,
    )
    results["models"]["cand_phreshphish_lex20_lgbm"] = {
        "evaluation": ev_b.to_canonical_dict(),
        "subgroups": _subgroup_summary(p_test_b, y_test.tolist(), test_hks, thr_b),
    }

    # Also evaluate Candidate B at standard 0.50 operating point for reference
    ev_b_050 = evaluate_predictions(
        labels=y_test.tolist(),
        scores=p_test_b.tolist(),
        detector="phishing_url",
        model_version="cand_phreshphish_lex20_lgbm_ref050",
        dataset_id="phreshphish_v1_0_1_disjoint_temporal_test",
        dataset_time_range=test_range,
        threshold=0.50,
        threshold_source="fixed_reference_0.50",
        score_semantics="raw_probability_estimate",
        calibration_status="CALIBRATION_BLOCKED",
        independence_status="INDEPENDENT_DISJOINT_2025_TEST",
        sample_ids=test_ids,
        groups=test_groups,
        model_fingerprint=sha256_file(bst_b_path),
        scaler_fingerprint=sha256_file(sc_b_path),
        n_boot=200,
        seed=42,
    )
    results["models"]["cand_phreshphish_lex20_lgbm_ref050"] = {
        "evaluation": ev_b_050.to_canonical_dict(),
        "subgroups": _subgroup_summary(p_test_b, y_test.tolist(), test_hks, 0.50),
    }

    out_json = OUT_DIR / "candidate_eval_report.json"
    out_json.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print("SPLIT:", results["split_audit"])
    for name, block in results["models"].items():
        e = block["evaluation"]
        print(
            f"{name}: thr={e['threshold']} AUC={e['roc_auc']:.4f} PR={e['pr_auc']:.4f} "
            f"Prec={e['precision']:.4f} Rec={e['recall']:.4f} F1={e['f1']:.4f} "
            f"FPR={e['false_positive_rate']:.4f} FNR={e['false_negative_rate']:.4f} "
            f"Brier={e['brier_score']:.4f} ECE={e['ece']:.4f} CM={e['confusion_matrix']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
