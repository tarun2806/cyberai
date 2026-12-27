#!/usr/bin/env python3
"""Phase 3 — Phishing URL Model Training & Evaluation (8 core vs 24 engineered features)."""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
sys.path.insert(0, str(ROOT))
from backend.training.preprocessing.url_features import URL_FEATURE_COLUMNS

SEED = 42
OUT_DIR = ROOT / "artifacts/training_candidates/phishing_url"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def recall_at_fpr(y_true, y_prob, target_fpr: float) -> float:
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    idx = np.where(fpr <= target_fpr)[0]
    return float(tpr[idx[-1]]) if len(idx) > 0 else 0.0


def eval_metrics(y_true, y_prob, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()
    return {
        "threshold": float(threshold),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 5),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 5),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 5),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 5),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 5),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 5),
        "fpr": round(float(fp / (fp + tn)) if (fp + tn) else 0.0, 5),
        "fnr": round(float(fn / (fn + tp)) if (fn + tp) else 0.0, 5),
        "recall_at_fpr_1pct": round(recall_at_fpr(y_true, y_prob, 0.01), 5),
        "recall_at_fpr_5pct": round(recall_at_fpr(y_true, y_prob, 0.05), 5),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def main():
    t0_all = time.time()
    phi_path = ROOT / "data/phishing/processed/url/phiusiil_urls_v1_fe24.parquet"
    us_path = ROOT / "data/phishing/processed/url/urlset_legacy_2013_fe24.parquet"
    phi = pd.read_parquet(phi_path)
    us = pd.read_parquet(us_path)

    tr = phi[phi["split"] == "train"]
    va = phi[phi["split"] == "val"]
    te = phi[phi["split"] == "test"]
    y_tr, y_va, y_te = tr["label"].to_numpy(), va["label"].to_numpy(), te["label"].to_numpy()
    y_us = us["label"].to_numpy()

    experiments = {
        "core8": (URL_FEATURE_COLUMNS[:8], ROOT / "data/phishing/processed/transformers/phiusiil_url_core8_standard_scaler.joblib"),
        "fe24": (URL_FEATURE_COLUMNS, ROOT / "data/phishing/processed/transformers/phiusiil_url_fe24_standard_scaler.joblib"),
    }

    results = {}
    for exp_name, (cols, scaler_path) in experiments.items():
        print(f"\n=== PHISHING URL EXPERIMENT: {exp_name} ({len(cols)} features) ===", flush=True)
        scaler = joblib.load(scaler_path)
        X_tr_raw, X_va_raw, X_te_raw = tr[cols], va[cols], te[cols]
        X_us_raw = us[cols]
        X_tr_sc = scaler.transform(X_tr_raw)
        X_va_sc = scaler.transform(X_va_raw)
        X_te_sc = scaler.transform(X_te_raw)
        X_us_sc = scaler.transform(X_us_raw)

        models = {
            "logreg": (LogisticRegression(max_iter=1000, random_state=SEED, n_jobs=-1), True),
            "random_forest": (RandomForestClassifier(n_estimators=200, max_depth=18, random_state=SEED, n_jobs=-1), False),
            "lightgbm": (lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, subsample_for_bin=100000, random_state=SEED, n_jobs=-1, verbose=-1), False),
            "xgboost": (xgb.XGBClassifier(n_estimators=400, learning_rate=0.05, max_depth=8, eval_metric="logloss", random_state=SEED, n_jobs=-1, tree_method="hist"), False),
        }

        exp_res = {}
        for mname, (clf, needs_scale) in models.items():
            t0 = time.time()
            Xtr = X_tr_sc if needs_scale else X_tr_raw
            Xva = X_va_sc if needs_scale else X_va_raw
            Xte = X_te_sc if needs_scale else X_te_raw
            Xus = X_us_sc if needs_scale else X_us_raw

            clf.fit(Xtr, y_tr)
            fit_sec = round(time.time() - t0, 2)

            p_tr = clf.predict_proba(Xtr)[:, 1]
            p_va = clf.predict_proba(Xva)[:, 1]
            p_te = clf.predict_proba(Xte)[:, 1]
            p_us = clf.predict_proba(Xus)[:, 1]

            # Save model
            mpath = OUT_DIR / f"phishing_url_{exp_name}_{mname}.joblib"
            joblib.dump(clf, mpath)

            # Feature importance
            fi = {}
            if hasattr(clf, "feature_importances_"):
                fi = {cols[i]: round(float(v), 5) for i, v in enumerate(clf.feature_importances_)}
            elif hasattr(clf, "coef_"):
                fi = {cols[i]: round(float(v), 5) for i, v in enumerate(clf.coef_[0])}

            m_tr = eval_metrics(y_tr, p_tr)
            m_va = eval_metrics(y_va, p_va)
            m_te = eval_metrics(y_te, p_te)
            m_us = eval_metrics(y_us, p_us)

            exp_res[mname] = {
                "model_path": str(mpath.relative_to(ROOT)),
                "model_sha256": sha256_file(mpath),
                "fit_seconds": fit_sec,
                "train_metrics": m_tr,
                "val_metrics": m_va,
                "test_metrics": m_te,
                "external_urlset_2013_metrics": m_us,
                "overfit_gap_auc_tr_minus_va": round(m_tr["roc_auc"] - m_va["roc_auc"], 5),
                "feature_importance": dict(sorted(fi.items(), key=lambda kv: -abs(kv[1]))),
            }
            print(f"  {exp_name}/{mname:13s} ({fit_sec:5.2f}s) | val F1={m_va['f1']:.4f} AUC={m_va['roc_auc']:.4f} | test F1={m_te['f1']:.4f} AUC={m_te['roc_auc']:.4f} FPR={m_te['fpr']:.4f} | urlset13 AUC={m_us['roc_auc']:.4f}", flush=True)
        results[exp_name] = exp_res

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "total_seconds": round(time.time() - t0_all, 2),
        "primary_dataset": str(phi_path.relative_to(ROOT)),
        "primary_dataset_sha256": sha256_file(phi_path),
        "external_benchmark": str(us_path.relative_to(ROOT)),
        "split_sizes": {"train": len(tr), "val": len(va), "test": len(te), "external_urlset_2013": len(us)},
        "experiments": results,
    }
    (OUT_DIR / "phishing_url_results.json").write_text(json.dumps(summary, indent=2))
    print(f"\nDone. Total {summary['total_seconds']}s. Wrote phishing_url_results.json")


if __name__ == "__main__":
    main()
