"""Retrain and independently evaluate Core-8 Phishing URL models on PhiUSIIL.

Matches the exact live inference contract of PhishingAgent._extract_url_features():
    ['url_length', 'digit_count', 'special_count', 'has_at',
     'has_dash', 'has_dot', 'has_double_slash', 'entropy']

Does NOT overwrite existing production artifacts under artifacts/phishing/.
Saves native-format models + metadata JSON + SHA-256 manifest under:
    artifacts/models/phishing_url/
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import StandardScaler

SEED = 42
REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "artifacts" / "models" / "phishing_url"

CORE8 = [
    "url_length",
    "digit_count",
    "special_count",
    "has_at",
    "has_dash",
    "has_dot",
    "has_double_slash",
    "entropy",
]

PHIUSIIL_PATH = REPO_ROOT / "data" / "phishing" / "processed" / "url" / "phiusiil_urls_v1_fe24.parquet"
EXT_PATH = REPO_ROOT / "data" / "phishing" / "processed" / "url" / "urlset_legacy_2013_fe24.parquet"
PROD_URL_MODEL = REPO_ROOT / "artifacts" / "phishing" / "phishing_url_xgboost_v2.pkl"
PROD_URL_SCALER = REPO_ROOT / "artifacts" / "scalers" / "phishing_url_scaler_v2.pkl"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def metrics(y_true: np.ndarray, probs: np.ndarray, thr: float = 0.5) -> Dict[str, Any]:
    pred = (probs >= thr).astype(int)
    tn, fp, fn, tp = (int(x) for x in confusion_matrix(y_true, pred, labels=[0, 1]).ravel())
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    return {
        "n": int(len(y_true)),
        "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(y_true, pred)), 4),
        "precision": round(float(precision_score(y_true, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
        "pr_auc": round(float(average_precision_score(y_true, probs)), 4),
        "brier": round(float(brier_score_loss(y_true, probs)), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def select_threshold_val(y_val: np.ndarray, val_probs: np.ndarray, max_fpr: float = 0.02) -> float:
    best_thr = 0.5
    best_f1 = -1.0
    for thr in np.linspace(0.10, 0.90, 81):
        m = metrics(y_val, val_probs, float(thr))
        if m["fpr"] <= max_fpr and m["f1"] > best_f1:
            best_f1 = m["f1"]
            best_thr = float(thr)
    return round(best_thr, 4)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/4] Loading PhiUSIIL & external legacy urlset datasets...")
    df = pd.read_parquet(PHIUSIIL_PATH, columns=["URL", "label", "split"] + CORE8)
    ext = pd.read_parquet(EXT_PATH, columns=["URL", "label"] + CORE8)

    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]
    print(f"    PhiUSIIL splits -> train={len(tr):,}, val={len(va):,}, test={len(te):,} | ext={len(ext):,}")

    X_tr, y_tr = tr[CORE8], tr["label"].astype(int).to_numpy()
    X_va, y_va = va[CORE8], va["label"].astype(int).to_numpy()
    X_te, y_te = te[CORE8], te["label"].astype(int).to_numpy()
    X_ext, y_ext = ext[CORE8], ext["label"].astype(int).to_numpy()

    # Slice external by explicit scheme presence (honest population audit)
    ext_has_scheme = ext["URL"].astype(str).str.contains(r"^https?://", case=False, regex=True).to_numpy()
    print(f"    External scheme-present={int(ext_has_scheme.sum()):,}, scheme-less={int((~ext_has_scheme).sum()):,}")

    # Train-only StandardScaler
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_va_s = scaler.transform(X_va)
    X_te_s = scaler.transform(X_te)
    X_ext_s = scaler.transform(X_ext)

    scaler_path = OUT_DIR / "phishing_url_core8_scaler_v1.joblib"
    joblib.dump(scaler, scaler_path)

    # Evaluate existing production baseline on EXACT same splits
    print("[2/4] Evaluating existing production phishing_url_xgboost_v2.pkl...")
    prod_model = joblib.load(PROD_URL_MODEL)
    prod_scaler = joblib.load(PROD_URL_SCALER)
    p_te = prod_model.predict_proba(prod_scaler.transform(X_te))[:, 1]
    p_ext = prod_model.predict_proba(prod_scaler.transform(X_ext))[:, 1]
    results: Dict[str, Any] = {
        "production_v2_baseline": {
            "internal_test": metrics(y_te, p_te, 0.5),
            "external_all": metrics(y_ext, p_ext, 0.5),
            "external_scheme_present": metrics(y_ext[ext_has_scheme], p_ext[ext_has_scheme], 0.5) if ext_has_scheme.sum() > 0 else None,
            "external_schemeless": metrics(y_ext[~ext_has_scheme], p_ext[~ext_has_scheme], 0.5) if (~ext_has_scheme).sum() > 0 else None,
        }
    }

    print("[3/4] Training Core-8 LightGBM, XGBoost, and RandomForest candidates...")
    saved_models = [
        {
            "name": scaler_path.name,
            "format": "joblib",
            "role": "scaler",
            "sha256": sha256_file(scaler_path),
            "size_bytes": int(scaler_path.stat().st_size),
        }
    ]

    # 1. LightGBM (native .txt format)
    t0 = time.perf_counter()
    lgbm = lgb.LGBMClassifier(
        n_estimators=250,
        learning_rate=0.05,
        num_leaves=31,
        subsample_for_bin=100000,
        class_weight="balanced",
        random_state=SEED,
        n_jobs=-1,
        verbose=-1,
    )
    lgbm.fit(X_tr_s, y_tr)
    lgbm_s = round(time.perf_counter() - t0, 2)
    lgbm_va = lgbm.predict_proba(X_va_s)[:, 1]
    lgbm_thr = select_threshold_val(y_va, lgbm_va, max_fpr=0.02)
    lgbm_te = lgbm.predict_proba(X_te_s)[:, 1]
    lgbm_ext = lgbm.predict_proba(X_ext_s)[:, 1]
    lgbm_path = OUT_DIR / "phishing_url_core8_lgbm_v1.txt"
    lgbm.booster_.save_model(str(lgbm_path))
    results["core8_lightgbm"] = {
        "train_seconds": lgbm_s,
        "val_selected_threshold_fpr_le_2pct": lgbm_thr,
        "internal_test_0.50": metrics(y_te, lgbm_te, 0.5),
        "internal_test_val_thr": metrics(y_te, lgbm_te, lgbm_thr),
        "external_all_0.50": metrics(y_ext, lgbm_ext, 0.5),
        "external_scheme_present_0.50": metrics(y_ext[ext_has_scheme], lgbm_ext[ext_has_scheme], 0.5) if ext_has_scheme.sum() > 0 else None,
        "external_schemeless_0.50": metrics(y_ext[~ext_has_scheme], lgbm_ext[~ext_has_scheme], 0.5) if (~ext_has_scheme).sum() > 0 else None,
    }
    saved_models.append({"name": lgbm_path.name, "format": "lightgbm_txt", "role": "candidate", "sha256": sha256_file(lgbm_path), "size_bytes": int(lgbm_path.stat().st_size)})
    print(f"    LightGBM: int_AUC={results['core8_lightgbm']['internal_test_0.50']['roc_auc']} ext_AUC={results['core8_lightgbm']['external_all_0.50']['roc_auc']} ({lgbm_s}s)")

    # 2. XGBoost (native .json format)
    t0 = time.perf_counter()
    pos_w = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))
    xgbm = xgb.XGBClassifier(
        n_estimators=250,
        learning_rate=0.05,
        max_depth=6,
        scale_pos_weight=pos_w,
        eval_metric="logloss",
        random_state=SEED,
        n_jobs=-1,
    )
    xgbm.fit(X_tr_s, y_tr)
    xgb_s = round(time.perf_counter() - t0, 2)
    xgb_va = xgbm.predict_proba(X_va_s)[:, 1]
    xgb_thr = select_threshold_val(y_va, xgb_va, max_fpr=0.02)
    xgb_te = xgbm.predict_proba(X_te_s)[:, 1]
    xgb_ext = xgbm.predict_proba(X_ext_s)[:, 1]
    xgb_path = OUT_DIR / "phishing_url_core8_xgb_v1.json"
    xgbm.get_booster().save_model(str(xgb_path))
    results["core8_xgboost"] = {
        "train_seconds": xgb_s,
        "val_selected_threshold_fpr_le_2pct": xgb_thr,
        "internal_test_0.50": metrics(y_te, xgb_te, 0.5),
        "internal_test_val_thr": metrics(y_te, xgb_te, xgb_thr),
        "external_all_0.50": metrics(y_ext, xgb_ext, 0.5),
        "external_scheme_present_0.50": metrics(y_ext[ext_has_scheme], xgb_ext[ext_has_scheme], 0.5) if ext_has_scheme.sum() > 0 else None,
        "external_schemeless_0.50": metrics(y_ext[~ext_has_scheme], xgb_ext[~ext_has_scheme], 0.5) if (~ext_has_scheme).sum() > 0 else None,
    }
    saved_models.append({"name": xgb_path.name, "format": "xgboost_json", "role": "candidate", "sha256": sha256_file(xgb_path), "size_bytes": int(xgb_path.stat().st_size)})
    print(f"    XGBoost : int_AUC={results['core8_xgboost']['internal_test_0.50']['roc_auc']} ext_AUC={results['core8_xgboost']['external_all_0.50']['roc_auc']} ({xgb_s}s)")

    # 3. RandomForest (joblib baseline)
    t0 = time.perf_counter()
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=16,
        class_weight="balanced",
        random_state=SEED,
        n_jobs=-1,
    )
    rf.fit(X_tr_s, y_tr)
    rf_s = round(time.perf_counter() - t0, 2)
    rf_va = rf.predict_proba(X_va_s)[:, 1]
    rf_thr = select_threshold_val(y_va, rf_va, max_fpr=0.02)
    rf_te = rf.predict_proba(X_te_s)[:, 1]
    rf_ext = rf.predict_proba(X_ext_s)[:, 1]
    rf_path = OUT_DIR / "phishing_url_core8_rf_v1.joblib"
    joblib.dump(rf, rf_path)
    results["core8_random_forest"] = {
        "train_seconds": rf_s,
        "val_selected_threshold_fpr_le_2pct": rf_thr,
        "internal_test_0.50": metrics(y_te, rf_te, 0.5),
        "internal_test_val_thr": metrics(y_te, rf_te, rf_thr),
        "external_all_0.50": metrics(y_ext, rf_ext, 0.5),
        "external_scheme_present_0.50": metrics(y_ext[ext_has_scheme], rf_ext[ext_has_scheme], 0.5) if ext_has_scheme.sum() > 0 else None,
        "external_schemeless_0.50": metrics(y_ext[~ext_has_scheme], rf_ext[~ext_has_scheme], 0.5) if (~ext_has_scheme).sum() > 0 else None,
    }
    saved_models.append({"name": rf_path.name, "format": "joblib", "role": "candidate", "sha256": sha256_file(rf_path), "size_bytes": int(rf_path.stat().st_size)})
    print(f"    RF      : int_AUC={results['core8_random_forest']['internal_test_0.50']['roc_auc']} ext_AUC={results['core8_random_forest']['external_all_0.50']['roc_auc']} ({rf_s}s)")

    # Save versioned metadata manifest
    print("[4/4] Writing metadata manifest...")
    manifest = {
        "model_family": "phishing_url",
        "feature_contract_version": "phishing_url_core8_v1",
        "features": CORE8,
        "label_mapping": {"0": "legitimate", "1": "phishing"},
        "dataset_train": str(PHIUSIIL_PATH.relative_to(REPO_ROOT)),
        "dataset_external_eval": str(EXT_PATH.relative_to(REPO_ROOT)),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "frameworks": {
            "lightgbm": lgb.__version__,
            "xgboost": xgb.__version__,
            "sklearn": sklearn.__version__,
            "joblib": joblib.__version__,
            "numpy": np.__version__,
        },
        "artifacts": saved_models,
        "evaluation": results,
        "production_eligibility": "SHADOW_OR_SCHEME_PRESENT_ONLY_PENDING_EXTERNAL_PARITY",
        "known_limitations": [
            "External urlset_legacy_2013 is predominantly scheme-less whereas PhiUSIIL contains scheme-present URLs.",
            "Production artifacts under artifacts/phishing/ were NOT modified.",
        ],
    }
    out_json = OUT_DIR / "model_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2))
    print(f"Done. Saved manifest to {out_json.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
